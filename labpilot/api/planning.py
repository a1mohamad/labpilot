"""The model call of the INVESTIGATOR: it reads the notebook and plans the next jobs."""

from __future__ import annotations

from dataclasses import replace

from labpilot.agent import (
    PLAN_TOOL_NAME,
    Case,
    Plan,
    State,
    TakeTurn,
    Turn,
    TurnError,
    plan_schema,
    read_plan,
)
from labpilot.api.finding_lines import notebook_text
from labpilot.api.repeating import new_jobs
from labpilot.api.start_facts import StartFacts
from labpilot.api.tool_calls import ask_tool
from labpilot.llm import LLMClient, Tool
from labpilot.prompts import PLAN_MAX_TOKENS, WANTS, build_plan_prompt

# How many names of unread code one turn reads.
UNREAD_SHOWN = 40


def make_planner(client: LLMClient, facts: StartFacts) -> TakeTurn:
    def take_turn(state: State, case: Case, turn: Turn) -> Plan:
        notes = state["notes"]
        unread = [place.label for place in turn.unread[:UNREAD_SHOWN]]
        if len(turn.unread) > UNREAD_SHOWN:
            unread.append(f"and {len(turn.unread) - UNREAD_SHOWN} more")
        readable: list[Plan] = []
        refused = False

        def read(arguments: dict[str, object]) -> Plan:
            nonlocal refused
            plan = read_plan(
                arguments,
                works=case.works,
                findings=len(notes.findings),
                most=turn.most,
            )
            if turn.must and not plan.jobs and not plan.not_here:
                readable.append(plan)
                raise TurnError("this round needs a job: nothing was followed yet")
            fresh = new_jobs(plan.jobs, notes.jobs)
            plan = replace(plan, jobs=fresh, repeated=len(plan.jobs) - len(fresh))
            readable.append(plan)
            # A loop that sends its readers the same way again learns nothing. Another
            # model may see another way, but only one more is asked.
            if plan.repeated and not fresh and not refused:
                refused = True
                raise TurnError("every job of this plan was done before")
            return plan

        made = ask_tool(
            client,
            build_plan_prompt(
                case.brief,
                WANTS[case.wants],
                sides=tuple(case.works),
                start=facts.for_turns(case, notes),
                notes=notebook_text(notes),
                unread=unread,
                turn=turn.number,
                turns=turn.rounds,
                most=turn.most,
                quiet=turn.quiet,
                must=turn.must,
            ),
            tool=Tool(
                name=PLAN_TOOL_NAME,
                description="Say what explains the question and plan the next jobs.",
                parameters=plan_schema(last=not turn.most),
            ),
            max_tokens=PLAN_MAX_TOKENS,
            read=read,
            errors=(TurnError,),
        )
        if made is None and not readable:
            raise TurnError("no tier could take a turn")
        # When every model leaves the list empty, code plans the job (think.py), and
        # what they said about the findings is kept.
        return made or readable[-1]

    return take_turn
