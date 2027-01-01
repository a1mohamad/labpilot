from __future__ import annotations

import logging
from functools import partial

import psycopg
from langgraph.graph.state import CompiledStateGraph
from langgraph.types import Command
from psycopg_pool import ConnectionPool

from labpilot.agent import (
    NORMAL,
    FollowLinksTool,
    Parts,
    ReadTool,
    TextSearchTool,
    build_graph,
    case_of,
    mode_named,
)
from labpilot.api.answering import Shown, make_answerer
from labpilot.api.best_places import make_best_places
from labpilot.api.chains import (
    compare_readers,
    for_task,
    job_reader,
    two_readers,
    two_voices,
)
from labpilot.api.checkpoints import open_saver, prune
from labpilot.api.choosing import make_chooser
from labpilot.api.claims import make_claims_extractor
from labpilot.api.clearing import make_clearer
from labpilot.api.contracts import Comparison, Question
from labpilot.api.deciding import make_decider
from labpilot.api.errors import ArtifactSidesClash, InvalidQuestion, NothingToAnswer
from labpilot.api.followups import last_answer_text
from labpilot.api.gate import halt_answer, make_gate
from labpilot.api.pieces import QuestionPieces
from labpilot.api.planning import make_planner
from labpilot.api.proving import make_finding_checker
from labpilot.api.repeating import find_repeats
from labpilot.api.reranking import rank
from labpilot.api.saved import SavedResults, saved_claims, saved_gate, saved_summary
from labpilot.api.saved_looks import SavedTool, known_findings
from labpilot.api.second_look import SecondLook
from labpilot.api.side_search import search_or_nothing
from labpilot.api.start_facts import StartFacts, copied
from labpilot.api.statements import statement_jobs
from labpilot.api.summaries import (
    make_summarizer,
    or_no_summary,
    stored_summary,
    summary_chain,
)
from labpilot.api.tools import BugCheckTool, CompareTool, ResultsTool, SearchTool
from labpilot.api.tools.judging import Judges
from labpilot.api.working import make_job_reader, make_suspect_judge
from labpilot.api.works import LoadedWorks
from labpilot.clock import question_clock
from labpilot.llm import LLMClient

logger = logging.getLogger(__name__)

# How many chunks the search of the first turn brings for a side (10 to 20 for both).
FIRST_CHUNKS = 8


def ask(
    conn: psycopg.Connection,
    a_id: str,
    b_id: str,
    *,
    question: str,
    client: LLMClient,
    thread_id: str | None = None,
    pool: ConnectionPool | None = None,
    reply: str | None = None,
    mode: str = NORMAL,
) -> Comparison | Question:
    """Answer a question about up to two STORED artifacts (D170, D171).

    An empty id means "no file in that slot": then it is a chat answer. The graph makes
    the question clear, decides what it needs, and lets the agent investigate. `mode` is
    quick, normal or deep: how much of the graph the question may use (agent/mode.py).
    """
    if not question.strip():
        raise InvalidQuestion("question must not be empty")

    seconds = mode_named(mode).seconds
    a_id, b_id = _in_their_own_slots(a_id, b_id)
    saved, shown = SavedResults(conn), Shown()
    saver = open_saver(_saving_place(conn, pool)) if thread_id else None
    parts = _parts(conn, client, saved=saved, shown=shown, mode=mode)
    graph: CompiledStateGraph = build_graph(parts, checkpointer=saver)
    start = {"question": question, "a": a_id, "b": b_id, "mode": mode}
    if thread_id is None:
        with question_clock(seconds):
            final = graph.invoke(start)
    else:
        config = {"configurable": {"thread_id": thread_id}}
        # A reply goes on from the pause the last call left. The empty text is a
        # skip. It is never None: `Command(resume=None)` crashes LangGraph 1.2.12.
        if reply is not None and not graph.get_state(config).next:
            raise NothingToAnswer("this chat is not waiting for an answer")
        given = start if reply is None else Command(resume=reply)
        with question_clock(seconds):
            final = graph.invoke(given, config, durability="exit")
        _forget_old_copies(_saving_place(conn, pool), thread_id)
    if "__interrupt__" in final:
        return Question(text=final["__interrupt__"][0].value["question"])
    return Comparison(
        result=final["result"],
        chunks=shown.chunks,
        prompt=shown.prompt,
        totals=shown.totals,
        reused=tuple(saved.reused),
    )


def _in_their_own_slots(a_id: str, b_id: str) -> tuple[str, str]:
    """Put a LONE artifact in the slot of its own side.

    The id carries its side (`A-9f2c...`, `B-3e8a...`), and the graph reads slot `a` as
    side A and slot `b` as side B. So a subject sent alone in slot `a` would be read as
    a reference. With two ids each must stand in its own slot.
    """
    if a_id and b_id:
        if a_id[:1] == b_id[:1]:
            raise ArtifactSidesClash(
                f"both {a_id!r} and {b_id!r} are side {a_id[:1]!r}: a comparison needs "
                "one of each"
            )
        return (b_id, a_id) if a_id.startswith("B-") else (a_id, b_id)
    lone = a_id or b_id
    return ("", lone) if lone.startswith("B-") else (lone, "")


def _saving_place(
    conn: psycopg.Connection, pool: ConnectionPool | None
) -> psycopg.Connection | ConnectionPool:
    """Where the chat is saved and pruned: the pool when there is one.

    The save runs at the END of a message, after a report that can take many
    minutes. The connection of the request sat idle all that time, and on
    2026-10-25 such a connection was closed by the server after a 7.5-minute
    report ("server closed the connection unexpectedly"), so the answer would
    have been lost at the save. A pool checks a connection before it hands it
    out.
    """
    if pool is None:
        return conn
    if pool.closed:
        pool.open(wait=False)
    return pool


def _forget_old_copies(
    conn: psycopg.Connection | ConnectionPool, thread_id: str
) -> None:
    try:
        prune(conn, thread_id)
    except psycopg.Error:
        logger.warning(
            "could not delete old copies of chat %s", thread_id, exc_info=True
        )


def _parts(
    conn: psycopg.Connection,
    client: LLMClient,
    *,
    saved: SavedResults,
    shown: Shown,
    mode: str = NORMAL,
) -> Parts:
    """The graph with the real functions in it.

    `agent/` may not import a model or the database, so it gets them here. The works of
    the question are loaded once (`works`) and every step reads the same ones.
    """
    works = LoadedWorks(conn)
    pieces = QuestionPieces(works)
    facts = StartFacts(pieces)
    summary = stored_summary(saved)
    reader, strong_reader = compare_readers(for_task(client, "compare"))
    judge_voices = two_voices(for_task(client, "judge"))
    hunters = two_readers(for_task(client, "bug_check"))
    # With a loop nobody waits for a strong model: one reads in the background
    # (second_look.py). The last check of the findings is quick too (prove.py).
    loop = mode_named(mode).rounds > 0
    who = "quick readers" if loop else ""
    tools = {
        tool.name: tool
        for tool in (
            ReadTool(),
            TextSearchTool(),
            FollowLinksTool(),
            SearchTool(conn),
            SavedTool(
                CompareTool(
                    reader,
                    facts.for_compare,
                    strong=None if loop else strong_reader,
                    changed_copy=lambda works: bool(copied(pieces, works).places),
                ),
                saved,
                who,
            ),
            SavedTool(
                BugCheckTool(
                    hunters[-1:] if loop else hunters,
                    judge_voices[:1] if loop else judge_voices,
                ),
                saved,
                who,
            ),
            ResultsTool(for_task(client, "investigate")),
        )
    }

    def search(work, queries, files):
        return search_or_nothing(
            conn, work, queries, sources=files, limit=FIRST_CHUNKS, rank=rank
        )

    return Parts(
        load=works.of,
        summarize=or_no_summary(
            saved_summary(saved, make_summarizer(conn, summary_chain(client)))
        ),
        extract_claims=saved_claims(
            saved,
            make_claims_extractor(
                conn,
                for_task(client, "claims"),
                rank=for_task(client, "claims_rank"),
                summary=summary,
            ),
        ),
        clear=make_clearer(for_task(client, "rewrite"), pieces),
        decide=make_decider(for_task(client, "decide")),
        gate=saved_gate(saved, make_gate(for_task(client, "gate"))),
        halt_answer=halt_answer,
        check_copies=partial(copied, pieces),
        best_places=make_best_places(),
        choose=make_chooser(for_task(client, "investigate"), pieces),
        search=search,
        tools=tools,
        take_turn=make_planner(for_task(client, "plan"), facts),
        statement_jobs=statement_jobs,
        read_job=make_job_reader(job_reader(for_task(client, "read_job")), search),
        second_look=SecondLook(strong_reader, hunters[0], facts),
        judge_suspects=make_suspect_judge(Judges(judge_voices[:1])),
        find_repeats=find_repeats,
        # The readers of the loop are the quick model. The second voice of the judges
        # leads with another one (two_voices); the first voice is the quick model again.
        # Not a strong one: its account must be free for the answer (proving.py).
        check_findings=make_finding_checker(
            job_reader(for_task(client, "check_findings"))
        ),
        answer=make_answerer(client, works.of, facts, shown),
        answer_text=last_answer_text,
        known=lambda state: known_findings(saved, state, case_of(state, works.of)),
    )
