"""ask(): whole questions through the real graph, the real tools and the real prompts.
Only the database, the embedder and the models are faked."""

import math

import pytest
from langgraph.checkpoint.memory import InMemorySaver

from labpilot.api import asking, saved, works
from labpilot.api.contracts import Question
from labpilot.api.errors import (
    ArtifactSidesClash,
    GenerationUnavailable,
    InvalidQuestion,
    NothingToAnswer,
    UnknownArtifactId,
)
from labpilot.api.finding_lines import DIFFERENT_LIST, PROVEN_LIST
from labpilot.clock import QUESTION_SECONDS, seconds_left
from labpilot.prompts import SITUATIONS, TASTE
from labpilot.store import StoredChunk, UnknownArtifact
from tests.fakes import (
    CLEAR,
    NEED,
    TRAIN_A,
    TRAIN_B,
    investigator,
    one_reading_fails,
)


@pytest.fixture
def stored(monkeypatch):
    """The database as dicts: the stored files, the saved results, the chats."""
    files = {"A-1": {"a.py": TRAIN_A}, "B-1": {"b.py": TRAIN_B}}
    rows, saver = {}, InMemorySaver()

    def read_chunks(conn, artifact_id):
        if artifact_id not in files:
            raise UnknownArtifact(f"no artifact {artifact_id!r}")
        return [
            StoredChunk(
                chunk_index=100 + n,
                text=text,
                source=source,
                start_line=1,
                end_line=text.count("\n") + 1,
                header=f"[{source}]",
            )
            for n, (source, text) in enumerate(files[artifact_id].items())
        ]

    def write(conn, key, kind, payload, *, artifacts):
        rows[key] = (kind, payload)

    monkeypatch.setattr(works, "read_chunks", read_chunks)
    monkeypatch.setattr(
        works, "read_files", lambda conn, artifact_id: files[artifact_id]
    )
    monkeypatch.setattr("labpilot.api.file_parts.read_chunks", read_chunks)
    monkeypatch.setattr(saved, "read_saved", lambda conn, key: rows.get(key))
    monkeypatch.setattr(
        saved,
        "read_saved_like",
        lambda conn, prefix: [v for k, v in rows.items() if k.startswith(prefix)],
    )
    monkeypatch.setattr(saved, "write_saved", write)
    monkeypatch.setattr(asking, "open_saver", lambda place: saver)
    monkeypatch.setattr(asking, "prune", lambda place, thread_id: None)
    return files


def ask(client, question="why worse?", a="A-1", b="B-1", **given):
    return asking.ask(object(), a, b, question=question, client=client, **given)


def test_a_small_pair_is_compared_and_the_answer_reads_the_code_of_the_finding(stored):
    client = investigator(list_differences=one_reading_fails())
    out = ask(client)
    prompt = client.prompts_of("")[-1]
    assert out.result.text.startswith("The rate is higher") and out.prompt == prompt
    assert "SUPPORTED: the rate" in prompt and "RATE = 0.5" in prompt
    assert "Why is B worse?" in prompt
    assert {chunk.side for chunk in out.chunks} == {"A", "B"}
    assert out.totals == {"A": 1, "B": 1}


def test_the_numbers_that_both_works_report_stand_in_the_prompt(stored):
    client = investigator()
    ask(client)
    prompt = client.prompts_of("")[-1]
    assert "Test accuracy: 0.91" in prompt and "Test accuracy: 0.72" in prompt


def test_nothing_found_ends_in_an_answer_that_still_sees_the_code(stored):
    client = investigator(
        list_differences={"differences": []},
        take_turn={"guesses": [], "actions": [], "done": True},
    )
    out = ask(client)
    prompt = client.prompts_of("")[-1]
    assert "(nothing was found)" in prompt and "RATE = 0.5" in prompt
    assert out.chunks and len(client.prompts_of("list_differences")) == 2


def test_when_every_check_fails_the_answer_is_told_that_nothing_was_checked(stored):
    client = investigator(list_differences=None, take_turn=None)
    ask(client)
    assert "DID NOT WORK (so it is NOT checked)" in client.prompts_of("")[-1]


def test_identical_files_are_answered_from_the_copy_check(stored):
    stored["B-1"] = {"copy.py": TRAIN_A}
    client = investigator()
    ask(client)
    assert client.prompts_of("list_differences") == []
    assert "identical to a file of A: 1 (copy.py)" in client.prompts_of("")[-1]


def test_a_changed_copy_sends_the_changed_lines_to_the_comparison(stored):
    same = "\n".join(f"value_{n} = compute({n})" for n in range(20))
    stored["A-1"] = {"m.py": same}
    stored["B-1"] = {"m.py": same.replace("compute(3)", "compute(99)")}
    client = investigator(list_differences={"differences": []})
    ask(client)
    prompt = client.prompts_of("list_differences")[0]
    assert "is a changed copy of A's m.py" in prompt
    assert "A: value_3 = compute(3)" in prompt and "B: value_3 = compute(99)" in prompt


def test_a_chat_without_files_asks_one_model_once(stored):
    client = investigator()
    out = ask(client, "what is Adam?", a="", b="")
    assert len(client.prompts) == 1 and out.chunks == () and out.totals is None


def test_a_fact_about_a_small_pair_reads_everything_and_asks_no_agent(stored):
    client = investigator(decide_need={**NEED, "wants": "check"})
    ask(client)
    names = [name for name, _ in client.prompts]
    assert "take_turn" not in names and "list_differences" not in names
    assert "(all of it)" in client.prompts_of("")[-1]


def test_the_same_question_again_reads_the_saved_check(stored):
    ask(investigator())
    client = investigator()
    out = ask(client)
    assert client.prompts_of("list_differences") == [] and out.reused == ("compare",)


def test_a_reference_alone_is_explained_and_never_checked(stored):
    client = investigator(decide_need={**NEED, "wants": "bugs"})
    ask(client, b="")
    assert client.prompts_of("list_suspects") == []
    assert "It is explained, not checked" in client.prompts_of("")[-1]


@pytest.mark.parametrize("slots", [("B-1", ""), ("", "B-1")])
def test_a_lone_work_stands_in_the_slot_of_its_own_side(stored, slots):
    client = investigator(decide_need={**NEED, "wants": "check"})
    out = ask(client, a=slots[0], b=slots[1])
    assert out.totals == {"B": 1}


def test_two_works_in_the_wrong_slots_are_put_right(stored):
    assert ask(investigator(), a="B-1", b="A-1").totals == {"A": 1, "B": 1}


def test_two_works_of_one_side_are_refused(stored):
    with pytest.raises(ArtifactSidesClash):
        ask(investigator(), a="B-1", b="B-2")


def test_an_unknown_work_is_a_404(stored):
    with pytest.raises(UnknownArtifactId):
        ask(investigator(), a="A-9")


def test_a_blank_question_is_refused(stored):
    with pytest.raises(InvalidQuestion):
        ask(investigator(), " ")


def test_when_nobody_writes_the_answer_the_error_reaches_the_page(stored):
    with pytest.raises(GenerationUnavailable):
        ask(investigator(text=None))


# ---- the chat


def test_a_follow_up_gets_the_earlier_question_and_the_last_answer(stored):
    ask(investigator(), thread_id="c")
    client = investigator()
    ask(client, "and the second?", thread_id="c")
    rewrite = client.prompts_of("write_question")[0]
    assert "Why is B worse?" in rewrite and "The rate is higher" in rewrite


def test_an_offer_to_ask_pauses_and_the_reply_reaches_the_checks(stored):
    client = investigator(write_question={**CLEAR, "ask": "Which score did you get?"})
    paused = ask(client, thread_id="c")
    assert paused == Question(text="Which score did you get?")
    assert client.prompts_of("list_differences") == []
    ask(client, thread_id="c", reply="0.72")
    assert "said: 0.72" in client.prompts_of("list_differences")[0]


def test_a_skip_goes_on_and_the_checks_hear_nothing_of_it(stored):
    client = investigator(write_question={**CLEAR, "ask": "Which score?"})
    ask(client, thread_id="c")
    ask(client, thread_id="c", reply="")
    assert "was asked and said" not in client.prompts_of("list_differences")[0]


def test_a_reply_to_a_chat_that_is_not_waiting_is_refused(stored):
    with pytest.raises(NothingToAnswer):
        ask(investigator(), thread_id="new", reply="0.72")
    client = investigator()
    ask(client, thread_id="c")
    with pytest.raises(NothingToAnswer):
        ask(client, thread_id="c", reply="0.72")


def test_the_old_copies_of_a_chat_are_deleted_after_every_message(stored, monkeypatch):
    cleaned = []
    monkeypatch.setattr(asking, "prune", lambda place, chat: cleaned.append(chat))
    ask(investigator(), thread_id="c")
    assert cleaned == ["c"]


def test_fast_gives_the_answer_without_a_turn_of_the_agent(stored):
    client = investigator()
    ask(client, fast=True)
    assert client.prompts_of("take_turn") == [] and client.prompts_of("")


@pytest.mark.parametrize("chat", [{}, {"thread_id": "a chat"}])
def test_the_whole_question_runs_on_one_clock(stored, chat):
    """Every model call of a question sees the same end, also in another thread, in a
    saved chat and without one."""
    client, left = investigator(), []
    generate = client.generate
    client.generate = lambda *a, **k: left.append(seconds_left()) or generate(*a, **k)
    ask(client, **chat)
    assert len(left) > 3
    assert all(0 < one <= QUESTION_SECONDS for one in left)
    assert seconds_left() == math.inf


def test_a_chat_answer_is_told_the_situation_of_its_question(stored, monkeypatch):
    """The small call before the answer is worth nothing when its result gets lost."""
    asked = []

    def situations(question, history, last_answer, *, files_open):
        asked.append((question, files_open))
        return (TASTE,)

    monkeypatch.setattr("labpilot.api.answering.chat_situations", situations)
    client = investigator()
    ask(client, "PyTorch or TensorFlow?", a="", b="")
    assert SITUATIONS[TASTE].write in client.prompts_of("")[-1]
    assert asked == [("PyTorch or TensorFlow?", False)]


def test_the_answer_reads_the_findings_in_lists_and_the_agent_reads_one(stored):
    """The agent needs the numbers of all findings; the answer, how to tell each."""
    client = investigator(list_differences=one_reading_fails())
    ask(client)
    answer, turn = client.prompts_of("")[-1], client.prompts_of("take_turn")[0]
    assert f"\n{PROVEN_LIST}\n" in answer and "\nFINDINGS\n" not in answer
    assert "\nFINDINGS\n" in turn and f"\n{PROVEN_LIST}\n" not in turn


@pytest.mark.parametrize(("wants", "told"), [("bugs", True), ("differ", False)])
def test_only_is_it_correct_keeps_the_differences_apart(stored, wants, told):
    client = investigator(decide_need={**NEED, "wants": wants})
    ask(client)
    assert (f"\n{DIFFERENT_LIST}\n" in client.prompts_of("")[-1]) is told


def test_a_check_that_left_nothing_open_is_answered_without_a_turn(stored):
    client = investigator()
    ask(client)
    assert client.prompts_of("take_turn") == []
    assert "RATE = 0.5" in client.prompts_of("")[-1]


def test_the_answer_reads_all_of_works_that_fit_and_not_only_the_places_found(stored):
    """It may see itself what no check wrote down, and a citation finds its line."""
    stored["B-1"] = {"b.py": TRAIN_B, "other.py": "SEED = 7\n"}
    client = investigator()
    out = ask(client)
    prompt = client.prompts_of("")[-1]
    assert "SEED = 7" in prompt and "SIDE B (all of it)" in prompt
    assert len([chunk for chunk in out.chunks if chunk.side == "B"]) == 2


def test_the_answer_reads_a_part_of_a_very_big_work_and_says_so(stored, monkeypatch):
    """More than the check: what it had no room for, in the order of the chances."""

    def first_ones(case):
        return {side: work.pieces() for side, work in case.works.items()}

    monkeypatch.setattr(asking, "make_best_places", lambda: first_ones)
    big = "\n".join(f"def f{n}():\n    return '{'x' * 200}'" for n in range(1500))
    stored["B-1"] = {"b.py": TRAIN_B, "big.py": big}
    client = investigator()
    ask(client)
    prompt = client.prompts_of("")[-1]
    assert "(all of it)" not in prompt.split("SIDE B")[1][:20]
    assert "def f1499()" not in prompt
    (checked, _) = client.prompts_of("list_differences")
    assert "def f500()" in prompt and "def f500()" not in checked
