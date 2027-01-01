"""THE LOOP of the investigator, with fakes: what follows from what, and when it ends
(docs page 45)."""

import time
from contextlib import contextmanager
from dataclasses import replace

import pytest

from labpilot import clock
from labpilot.agent import (
    BUGS,
    DEEP,
    DIFFER,
    DONE,
    EXPLAIN,
    MODES,
    NORMAL,
    NOT_CHECKED,
    QUICK,
    Finding,
    Fine,
    Job,
    Need,
    Notes,
    Place,
    Plan,
    Proof,
    Report,
    TurnError,
    build_graph,
)
from labpilot.agent.action import LINKS, READ, TEXT_SEARCH, Action
from labpilot.agent.finding import (
    BUG,
    CHANGES,
    DIFFERENCE,
    MAY_CHANGE,
    NOTHING,
    PROBABLE,
    PROVEN,
)
from labpilot.agent.graph import MAX_STEPS
from labpilot.agent.job import (
    BY_CODE,
    NOT_READ,
    READINGS,
    SECOND_LOOK,
    STATEMENTS,
)
from labpilot.agent.notes import Chain
from labpilot.agent.repeats import with_repeats
from labpilot.agent.start import Copied
from labpilot.agent.stop_rules import (
    MODEL_FAILED,
    NOTHING_NEW,
    NOTHING_OPEN,
    PROVING_SECONDS,
    READING_SECONDS,
    ROUND_LIMIT,
    TIME_LIMIT,
    TURN_SECONDS,
)
from labpilot.agent.tools import Look
from labpilot.clock import ANSWER_SECONDS, question_clock
from tests.fakes import A_CODE, FakeLook, FakeTool, Graph, work

B_FILES = {
    "b.py": "RATE = 0.5\n\n\ndef train(x):\n    return helper(x) * RATE\n",
    "more.py": "def helper(x):\n    return x + 1\n",
}
A_ALL, B_ALL = Place("A", "a.py", 1, 6), Place("B", "b.py", 1, 6)
HELPER = Place("B", "more.py", 1, 2, "helper")
MORE = Place("B", "more.py", 1, 3)
READ_ALL = (A_ALL, B_ALL, MORE)


def finding(what="the rate differs", quote="RATE = 0.5", **given):
    fields = {
        "effect": CHANGES,
        "how": "it learns faster",
        "a": Proof(A_ALL, "RATE = 0.1"),
        "b": Proof(B_ALL, quote),
        "sure": PROVEN,
    }
    return Finding(DIFFERENCE, what, **{**fields, **given})


def fine(quote="return x + 1"):
    return Fine("it adds one", Proof(HELPER, quote))


def job(text="follow the rate"):
    return Job(text, text)


def pair(first=None):
    """Two small works, and a first look that read everything."""
    graph = Graph(b=work("B", B_FILES))
    graph.compare = FakeTool("compare", first or Look("compared", read=READ_ALL))
    graph.reports = [Report(fine=(fine(),), read=READ_ALL)]
    return graph


def run(graph, mode=NORMAL, **given):
    asked = {"question": "why?", "a": "A-1", "b": "B-1", "mode": mode, **given}
    return build_graph(graph.parts()).invoke(asked)


def loop(graph):
    return [name for name in graph.calls if name in ("think", "read", "prove")]


def replace_clock(seconds):
    """As if the time ran on: so many seconds are left for the checks."""
    clock._ends_at.get()[0] = time.monotonic() + seconds + ANSWER_SECONDS


@contextmanager
def with_time_for_checks(seconds):
    with question_clock(seconds + ANSWER_SECONDS):
        yield


# ---- the modes


def test_quick_goes_from_the_first_look_to_the_answer():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),))]
    final = run(graph, QUICK)
    assert loop(graph) == [] and len(graph.compare.actions) == 1
    assert final["notes"].jobs == ()


def test_normal_always_thinks_again_after_it_has_seen_a_result():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    graph.reports = [Report(findings=(finding(),), fine=(fine(),), read=READ_ALL)]
    final = run(graph)
    assert loop(graph) == ["think", "read", "think", "prove"]
    # The second turn sees what the first round brought.
    assert graph.states[1]["notes"].findings == (finding(),)
    assert final["notes"].stopped == NOTHING_OPEN


def test_a_finding_of_the_first_look_does_not_end_the_loop():
    """227 of 272 saved runs ended with "the first check was enough"."""
    graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    run(graph)
    assert "read" in loop(graph)


@pytest.mark.parametrize("mode", [NORMAL, DEEP])
def test_only_the_rounds_of_the_mode_get_new_jobs(mode):
    graph = pair()
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(40)]
    graph.reports = [
        Report(findings=(finding(f"{n}", f"line {n}"),), read=READ_ALL)
        for n in range(40)
    ]
    final = run(graph, mode)
    rounds = MODES[mode].rounds
    assert len(final["notes"].jobs) == rounds
    # One more turn only says what explains the question: there is no room for a job.
    assert [turn.most > 0 for turn in graph.turns] == [True] * rounds + [False]
    assert final["notes"].stopped == ROUND_LIMIT


def test_a_second_reader_checks_the_findings_once_in_every_mode():
    for mode in MODES:
        graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
        run(graph, mode)
        assert graph.calls.count("prove") == 1
    nothing = pair()
    run(nothing, DEEP)
    assert "prove" not in nothing.calls


def test_the_second_reader_gets_only_what_matters_and_its_word_is_kept():
    small = finding("a small thing", "x", effect=NOTHING)
    graph = pair(Look("compared", findings=(small, finding()), read=READ_ALL))
    seen = []

    def check(case, findings):
        seen.extend(findings)
        return [replace(one, how="seen again") for one in findings]

    graph._check = check
    found = run(graph, DEEP)["notes"].findings
    assert [one.what for one in seen] == ["the rate differs"]
    assert {one.what: one.how for one in found}["the rate differs"] == "seen again"


# ---- a job


def test_code_that_a_reader_asked_for_stands_in_front_of_it_in_the_next_reading():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    need = Action(READ, b=("more.py::helper",))
    graph.reports = [
        Report(needs=(need,), fine=(fine("RATE = 0.5"),), read=(A_ALL, B_ALL)),
        Report(fine=(fine(),), read=READ_ALL),
    ]
    final = run(graph)
    first, second = graph.jobs
    assert first.asked == () and second.asked == (HELPER,)
    assert second.title == first.title and second.readings == 1
    (done,) = final["notes"].jobs
    assert done.status == DONE and done.readings == 2


def test_code_that_the_reader_had_already_starts_no_second_reading():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    need = Action(READ, b=("more.py::helper",))
    graph.reports = [Report(needs=(need,), fine=(fine(),), read=READ_ALL)]
    run(graph)
    assert len(graph.jobs) == 1


def test_a_name_that_no_file_has_is_written_down_as_missing():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    need = Action(READ, b=("settings.yaml",))
    graph.reports = [Report(needs=(need,), fine=(fine(),), read=READ_ALL)]
    assert run(graph)["notes"].absent == ("B: settings.yaml",)


def test_a_name_that_only_a_line_holds_is_opened_there_and_is_not_missing():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    need = Action(READ, b=("config.RATE",))
    graph.reports = [
        Report(needs=(need,), fine=(fine(),), read=(MORE,)),
        Report(fine=(fine(),), read=READ_ALL),
    ]
    final = run(graph)
    assert final["notes"].absent == ()
    assert [place.source for place in graph.jobs[1].asked] == ["b.py"]


def test_a_search_that_finds_nothing_is_told_to_the_same_reader():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    need = Action(TEXT_SEARCH, b=(".",), text="clip")
    graph.reports = [
        Report(needs=(need,), fine=(fine(),), read=READ_ALL),
        Report(fine=(fine(),), read=READ_ALL),
    ]
    run(graph)
    assert "nowhere in B" in graph.jobs[1].told[0]


def test_a_job_has_an_end_also_when_its_reader_always_asks_for_more():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    graph.reports = [
        Report(
            needs=(Action(TEXT_SEARCH, b=(".",), text=f"word{n}"),),
            fine=(fine(),),
            read=READ_ALL,
        )
        for n in range(20)
    ]
    (done,) = run(graph)["notes"].jobs
    assert done.readings == READINGS and done.status == DONE


def test_a_silent_reader_is_asked_once_more_and_then_told_as_not_checked():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    graph.reports = [None]
    notes = run(graph)["notes"]
    assert len(graph.jobs) == 2 and notes.jobs[0].status == NOT_CHECKED


def test_a_link_that_a_reader_asked_for_is_followed():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    graph.reports = [
        Report(needs=(Action(LINKS, b=("b.py::train",)),), read=(B_ALL,)),
        Report(fine=(fine(),), read=READ_ALL),
    ]
    run(graph)
    assert "more.py" in [place.source for place in graph.jobs[1].asked]


# ---- the judges


def suspect(what="a bug", quote="RATE = 0.5"):
    return Finding(BUG, what, CHANGES, "it breaks", b=Proof(B_ALL, quote))


def bug_hunt(*reports, jobs=2):
    graph = pair()
    graph.need = Need(True, ("B",), BUGS)
    graph.bug_check = FakeTool("bug_check", Look("checked", read=(B_ALL, MORE)))
    ways = tuple(job(f"way {n}") for n in range(jobs))
    graph.plans = [Plan(jobs=ways), Plan(jobs=(job("later"),)), Plan()]
    graph.reports = [Report(findings=given, read=READ_ALL) for given in reports]
    return graph


def test_the_suspects_of_a_whole_round_go_to_the_judges_together_and_once():
    same_again = suspect("the same in other words")
    graph = bug_hunt((suspect(),), (same_again, suspect("another", "x + 1")), ())
    notes = run(graph)["notes"]
    assert [[one.what for one in group] for group in graph.judged] == [
        ["a bug", "another"]
    ]
    assert [one.what for one in notes.findings] == ["a bug", "another"]


def test_a_suspect_that_was_thrown_out_is_kept_in_mind_and_not_judged_again():
    graph = bug_hunt((suspect(),), (suspect("true", "x + 1"),), (suspect(),))
    graph.thrown_out = {"a bug"}
    notes = run(graph)["notes"]
    assert len(graph.judged) == 1 and [f.what for f in notes.rejected] == ["a bug"]
    assert [one.what for one in notes.findings] == ["true"]


def test_every_reader_that_reports_a_known_mistake_counts_and_nobody_twice():
    """Three readers in one round, one more in the next: the same line, other words."""
    again = suspect("said in other words")
    first = [(suspect(), again), (again,), (again,)]
    graph = bug_hunt(*first, (again,), (), jobs=3)
    (one,) = run(graph, DEEP)["notes"].findings
    assert one.what == "a bug" and one.readers == 4 and len(graph.judged) == 1


@pytest.mark.parametrize("readers", [1, 2])
def test_one_voice_may_not_close_what_two_readers_opened(readers):
    """The quick judge denied the main cause of a question that two of four readers had
    reported. It stays as a doubt, and the second reader reads the code again."""
    graph = bug_hunt((suspect(),), *[(suspect("the same, again"),)] * (readers - 1), ())
    graph.thrown_out = {"a bug"}
    seen = []

    def check(case, findings):
        seen.extend(findings)
        return findings

    graph._check = check
    notes = run(graph)["notes"]
    assert len(notes.findings) == len(seen) == readers - 1
    assert len(notes.rejected) == 2 - readers
    if readers == 2:
        assert (seen[0].sure, seen[0].effect) == (PROBABLE, MAY_CHANGE)
        assert "a quick judge denies it" in seen[0].how


def test_suspects_without_a_judge_are_told_as_not_checked_and_never_as_wrong():
    graph = bug_hunt((suspect(),), ())
    graph._judge = lambda case, suspects, read: ((), len(suspects))
    notes = run(graph)["notes"]
    assert notes.findings == () and notes.rejected == ()
    assert "1 suspect(s) of the readers had no judge" in notes.failed


@pytest.mark.parametrize(("wish", "asked"), [(BUGS, 1), (DIFFER, 0)])
def test_what_b_does_not_do_is_a_mistake_only_after_a_judge_said_so(wish, asked):
    """A handbook names many methods, and a work need not have them all."""
    graph = pair()
    graph.need = Need(True, ("A", "B"), wish)
    graph.bug_check = FakeTool("bug_check", Look("checked"))
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    absent = finding("B has no second method", b=None, missing="B")
    graph.reports = [Report(findings=(absent,), read=READ_ALL)]
    graph.thrown_out = {"B has no second method"}
    notes = run(graph)["notes"]
    assert len(graph.judged) == asked and len(notes.findings) == 1 - asked


def test_a_difference_that_both_sides_show_needs_no_judge():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    graph.reports = [Report(findings=(finding(),), read=READ_ALL)]
    assert run(graph)["notes"].findings == (finding(),) and graph.judged == []


def test_the_same_fact_in_other_words_is_no_news_and_is_not_proved_twice():
    """A loop that counts it as news goes on for nothing; it stays in the notebook."""
    graph = pair()
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(9)]
    graph.reports = [Report(findings=(finding(),), read=READ_ALL)] + [
        Report(findings=(finding(f"again {n}", f"x = {n}"),), read=READ_ALL)
        for n in range(8)
    ]
    checked = []

    def check(case, findings):
        checked.extend(one.what for one in findings)
        return findings

    final = build_graph(graph.parts(check_findings=check)).invoke(
        {"question": "why?", "a": "A-1", "b": "B-1", "mode": DEEP}
    )
    notes = final["notes"]
    assert notes.stopped == NOTHING_NEW and len(notes.findings) == 3
    assert notes.repeats == (1, 2) and checked == ["the rate differs"]


@pytest.mark.parametrize("wish", [False, True], ids=["first look", "all bugs"])
def test_repeats_of_a_first_look_are_marked_too(wish):
    found = (finding(), finding("again", "x = 1"))
    graph = pair(Look("compared", findings=found, read=READ_ALL))
    graph.need = replace(graph.need, everything=wish)
    assert run(graph, QUICK)["notes"].repeats == (1,)


def test_the_first_finding_of_all_can_repeat_nothing():
    notes = Notes(findings=(finding(), finding("b", "y = 1")))
    assert with_repeats(notes, 0, lambda found, since: {0, 1}).repeats == (1,)
    # What was said before stands behind the others, for everybody who reads them.
    again = Notes(findings=(finding(), finding("b", "y = 1")), repeats=(0,))
    assert [number for number, _ in again.ordered] == [1, 0]
    one = Notes(findings=(finding(),))
    assert with_repeats(one, 0, lambda found, since: 1 / 0) == one


# ---- the second look


def with_a_second_look(graph, look=None, mode=NORMAL):
    built = build_graph(graph.parts(second_look=look or FakeLook(Report())))
    asked = {"question": "why?", "a": "A-1", "b": "B-1", "mode": mode}
    return built.invoke(asked)["notes"]


def busy_loop(rounds=9):
    """Every round brings something new."""
    graph = pair()
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(rounds)] + [Plan()]
    graph.reports = [
        Report(findings=(finding(f"{n}", f"line {n}"),), read=READ_ALL)
        for n in range(20)
    ]
    return graph


STRONG = Report(findings=(finding("seen by the strong one", "z = 1"),), read=READ_ALL)


def test_a_strong_model_reads_in_the_background_and_no_round_waits_for_it():
    """A round that waited for it took 85 seconds; its readers needed 12."""
    look = FakeLook(STRONG, after=1)
    graph = busy_loop()
    notes = with_a_second_look(graph, look)
    assert look.waited == [0.0, 0.0]
    (second,) = [one for one in notes.jobs if one.made_by == SECOND_LOOK]
    assert second.status == DONE and "1 new finding(s)" in second.result
    # It came after the first round, so the second turn did not know it, the third did.
    known = [[f.what for f in state["notes"].findings] for state in graph.states]
    assert STRONG.findings[0].what not in known[1] + known[0]
    assert STRONG.findings[0].what in known[2]


def test_a_loop_that_has_nothing_else_to_do_waits_for_the_strong_model():
    look = FakeLook(STRONG, after=9)
    graph = busy_loop(rounds=1)
    notes = with_a_second_look(graph, look)
    assert look.waited[0] == 0 and look.waited[-1] > 0
    assert "seen by the strong one" in [one.what for one in notes.findings]
    assert notes.stopped == NOTHING_OPEN


def test_a_quiet_round_is_no_end_while_the_strong_model_still_reads():
    look = FakeLook(STRONG, after=9)
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    notes = with_a_second_look(graph, look)
    assert [one.what for one in notes.findings] == ["seen by the strong one"]


def test_a_strong_model_that_is_silent_or_late_is_told_as_not_checked():
    for look in (FakeLook(None), FakeLook(STRONG, after=99)):
        notes = with_a_second_look(busy_loop(), look)
        (second,) = [one for one in notes.jobs if one.made_by == SECOND_LOOK]
        assert second.status == NOT_CHECKED
        assert "seen by the strong one" not in [one.what for one in notes.findings]


@pytest.mark.parametrize("why", ["explanation", "copy", "not here"])
def test_no_second_look_where_it_can_find_nothing(why):
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    if why == "explanation":
        long = "\n".join(f"def f{n}():\n    return '{'x' * 90}'" for n in range(3500))
        graph.works["B"] = work("B", {"big.py": long})
        graph.need = Need(True, ("B",), EXPLAIN)
    if why == "copy":
        graph.copied = Copied("one changed copy", places=(A_ALL, B_ALL))
    if why == "not here":
        graph.plans = [Plan(missing="the order", not_here="release.sh")]
    made = [one.made_by for one in with_a_second_look(graph).jobs]
    assert SECOND_LOOK not in made


# ---- the end


def test_the_loop_may_not_end_while_chosen_code_was_read_by_nobody():
    """The model plans nothing at once. Code knows what no reader has seen."""
    graph = pair(Look("compared a part", read=(A_ALL, B_ALL)))
    final = run(graph)
    (made,) = final["notes"].jobs
    assert made.made_by == NOT_READ and made.places == (MORE,)
    assert final["notes"].stopped == NOTHING_OPEN


def test_a_round_without_news_ends_nothing_while_code_is_unread():
    graph = pair(Look("compared a part", read=(A_ALL, B_ALL)))
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    graph.reports = [
        Report(fine=(fine("RATE = 0.5"),), read=(A_ALL, B_ALL)),
        Report(fine=(fine(),), read=READ_ALL),
    ]
    notes = run(graph)["notes"]
    assert [one.made_by for one in notes.jobs][1:] == [NOT_READ]


def test_code_that_never_fits_a_reader_is_named_and_not_asked_for_ever():
    graph = pair(Look("compared a part", read=(A_ALL, B_ALL)))
    graph.reports = [Report(fine=(fine("RATE = 0.5"),), read=(A_ALL, B_ALL))]
    notes = run(graph)["notes"]
    assert [one.made_by for one in notes.jobs] == [NOT_READ]
    assert notes.failed == ("code that no reader saw: B more.py",)


def test_a_file_that_is_there_and_too_big_to_open_is_not_told_as_missing():
    files = {**B_FILES, "big.py": "x = '" + "y " * 9_000 + "'\n"}
    graph = pair()
    graph.works["B"] = work("B", files)
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    need = Action(READ, b=("big.py",))
    graph.reports = [Report(needs=(need,), fine=(fine(),), read=READ_ALL)]
    assert run(graph)["notes"].absent == ()


def test_the_first_round_always_follows_something():
    """The first real run ended before one reading: the plan was empty, because the
    first look had a finding already (2026-12-31)."""
    graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
    final = run(graph)
    assert [one.made_by for one in final["notes"].jobs] == [BY_CODE]
    assert graph.turns[0].must


def test_when_the_asked_thing_is_not_there_nobody_hunts_for_other_things():
    """A question about a release script that was not uploaded cost 518 seconds and
    began its answer with seven other problems (2026-12-31)."""
    graph = pair()
    gone = Plan(missing="the order of the calls", not_here="release.sh")
    graph.plans = [gone]
    notes = run(graph, DEEP)["notes"]
    assert notes.jobs == () and notes.absent == ("release.sh",)
    assert notes.missing == "the order of the calls"


def test_deep_goes_on_until_a_round_has_brought_nothing_new():
    graph = pair()
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(40)]
    graph.reports = [
        Report(findings=(finding("news", "x = 1"),), read=READ_ALL),
        Report(fine=(fine(),), read=READ_ALL),
    ]
    run(graph, DEEP)
    assert [turn.must for turn in graph.turns] == [True, True, False, False]


def test_a_gap_that_the_model_names_becomes_a_job():
    graph = pair()
    graph.plans = [Plan(missing="what the helper does"), Plan()]
    final = run(graph)
    assert [one.text for one in final["notes"].jobs] == ["what the helper does"]


def test_a_gap_whose_jobs_were_all_done_before_is_no_new_job():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan(missing="why it is slow", repeated=2)]
    graph.reports = [Report(findings=(finding(),), read=READ_ALL)]
    notes = run(graph)["notes"]
    assert len(notes.jobs) == 1 and notes.stopped == NOTHING_OPEN


def test_a_job_is_never_planned_twice():
    graph = pair()
    graph.plans = [Plan(jobs=(job("Follow the  rate"),)), Plan(jobs=(job(),))]
    graph.reports = [Report(findings=(finding(),), read=READ_ALL)]
    final = run(graph)
    assert len(final["notes"].jobs) == 1 and final["notes"].stopped == NOTHING_OPEN


@pytest.mark.parametrize(("mode", "rounds"), [(NORMAL, 1), (DEEP, 2)])
def test_rounds_that_bring_nothing_new_end_the_loop(mode, rounds):
    graph = pair()
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(40)]
    final = run(graph, mode)
    assert len(final["notes"].jobs) == rounds
    assert final["notes"].stopped == NOTHING_NEW
    # It still looks back once, to say what explains the question and what is missing.
    assert [turn.most for turn in graph.turns][-1] == 0
    assert len(graph.turns) == rounds + 1


def test_after_a_round_without_news_deep_is_told_to_take_another_direction():
    graph = pair()
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(40)]
    run(graph, DEEP)
    assert [turn.quiet for turn in graph.turns] == [False, True, True]


def test_an_investigator_that_is_silent_does_not_end_the_reading():
    graph = pair(Look("compared a part", read=(A_ALL, B_ALL)))
    graph.plans = [TurnError("no tier")]
    final = run(graph)
    assert [one.made_by for one in final["notes"].jobs] == [NOT_READ]
    assert final["notes"].stopped == MODEL_FAILED and final["result"]


def test_no_turn_begins_when_its_result_could_not_be_used():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),))]
    with with_time_for_checks(TURN_SECONDS - 1):
        final = run(graph)
    assert loop(graph) == [] and final["notes"].stopped == TIME_LIMIT


def test_a_turn_that_is_too_late_for_a_job_only_says_what_explains_the_question():
    graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
    chain = Chain("it leads to it", (0,))
    graph.plans = [Plan(chains=(chain,), jobs=(job(),))]
    with with_time_for_checks(PROVING_SECONDS + TURN_SECONDS + READING_SECONDS - 1):
        notes = run(graph)["notes"]
    assert graph.turns[0].most == 0 and notes.jobs == ()
    assert notes.chains == (chain,) and notes.stopped == TIME_LIMIT


@pytest.mark.parametrize("mode", [NORMAL, DEEP])
def test_the_loop_keeps_the_time_of_the_second_reader(mode):
    """A loop that used all the time left it 22 seconds, and nobody answered."""
    enough = PROVING_SECONDS + TURN_SECONDS + READING_SECONDS
    for seconds, jobs in ((enough + 1, True), (enough - 1, False)):
        graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
        graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(9)]
        with with_time_for_checks(seconds):
            notes = run(graph, mode)["notes"]
        assert bool(notes.jobs) is jobs and loop(graph)[-1] == "prove"


def test_a_job_that_time_ran_out_for_is_told_as_not_checked():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),))]
    need = Action(READ, b=("more.py::helper",))
    graph.reports = [Report(needs=(need,), fine=(fine(),), read=(B_ALL,))]

    def slow(state, case, one):
        graph.jobs.append(one)
        replace_clock(PROVING_SECONDS + READING_SECONDS - 1)
        return graph.reports[0]

    graph._read = slow
    with with_time_for_checks(200):
        notes = run(graph)["notes"]
    assert len(graph.jobs) == 1 and graph.turns[-1].most == 0
    assert notes.jobs[0].status == NOT_CHECKED and notes.stopped == TIME_LIMIT


def test_the_longest_run_fits_under_the_hard_limit_of_steps():
    graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
    graph.plans = [Plan(jobs=(job(f"way {n}"),)) for n in range(99)]
    graph.reports = [
        Report(
            findings=(finding(f"what {n}", f"line {n}"),),
            needs=(Action(TEXT_SEARCH, b=(".",), text=f"word{n}"),),
            read=READ_ALL,
        )
        for n in range(99)
    ]
    built = build_graph(graph.parts())
    asked = {"question": "why?", "a": "A-1", "b": "B-1", "mode": DEEP}
    steps = sum(1 for _ in built.stream(asked, stream_mode="updates"))
    assert len(graph.jobs) == MODES[DEEP].rounds * READINGS
    assert steps < MAX_STEPS


# ---- what explains the question


def test_the_chains_of_the_last_turn_reach_the_answer_and_put_their_findings_first():
    big, small = finding("a", "x = 1"), finding("b", "y = 1", effect="may change")
    graph = pair(Look("compared", findings=(big, small), read=READ_ALL))
    graph.plans = [Plan(chains=(Chain("b leads to it", (1,)),))]
    notes = run(graph)["notes"]
    assert notes.chains[0].text == "b leads to it"
    assert [number for number, _ in notes.ordered] == [1, 0]


def test_a_silent_turn_keeps_what_was_understood_before():
    graph = pair(Look("compared", findings=(finding(),), read=READ_ALL))
    chain = Chain("it leads to it", (0,))
    graph.plans = [Plan(chains=(chain,), jobs=(job(),)), TurnError("no tier")]
    graph.reports = [Report(findings=(finding("news", "x = 1"),), read=READ_ALL)]
    notes = run(graph)["notes"]
    assert graph.calls.count("think") == 2 and notes.stopped == MODEL_FAILED
    assert notes.chains == (chain,)


# ---- every kind of question


def test_the_statements_of_a_paper_are_checked_in_the_first_round_only():
    graph = pair()
    graph.statements = (Job("Statements", "check them", made_by=STATEMENTS),)
    graph.plans = [Plan(jobs=(job(),)), Plan(jobs=(job("another way"),)), Plan()]
    graph.reports = [
        Report(findings=(finding(f"{n}", f"line {n}"),), read=READ_ALL)
        for n in range(9)
    ]
    jobs = run(graph)["notes"].jobs
    assert [one.made_by for one in jobs].count(STATEMENTS) == 1


def test_a_small_explanation_is_read_by_the_answer_and_needs_no_loop():
    graph = pair()
    graph.need = Need(True, ("B",), EXPLAIN)
    graph.plans = [Plan(jobs=(job(),))]
    assert run(graph, DEEP)["read_all"] and loop(graph) == []


def test_what_the_full_check_had_no_room_for_is_read_by_the_loop():
    files = {f"m{n}.py": "x = '" + "y" * 35_000 + "'" for n in range(10)}
    graph = Graph(b=work("B", files))
    graph.need = Need(True, ("B",), BUGS, everything=True)
    notes = run(graph, DEEP)["notes"]
    assert NOT_READ in {one.made_by for one in notes.jobs}
    assert not any("no room" in line for line in notes.failed)


def test_a_big_explanation_is_followed_by_the_loop():
    big = {
        "big.py": "\n".join(
            f"def f{n}():\n    return '{'x' * 90}'" for n in range(3500)
        )
    }
    graph = Graph(b=work("B", big))
    graph.need = Need(True, ("B",), EXPLAIN)
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    run(graph)
    assert loop(graph)[:2] == ["think", "read"]


def test_all_bugs_are_looked_for_by_code_first_and_then_by_the_loop():
    graph = pair()
    graph.need = Need(True, ("B",), BUGS, everything=True)
    graph.bug_check = FakeTool("bug_check", Look("checked", read=(B_ALL, MORE)))
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    run(graph)
    assert len(graph.bug_check.actions) == 1 and "read" in loop(graph)


def test_identical_files_need_no_loop():
    graph = pair()
    graph.copied = Copied("all files are identical", same=True)
    run(graph, DEEP)
    assert loop(graph) == []


def test_a_changed_copy_must_be_read_only_where_it_changed():
    graph = pair(Look("compared", read=(A_ALL, B_ALL)))
    graph.copied = Copied("one changed copy", places=(A_ALL, B_ALL))
    assert NOT_READ not in {one.made_by for one in run(graph)["notes"].jobs}


# ---- the notebook


def test_a_step_that_is_right_stands_there_once():
    notes = Notes().with_fine([fine(), fine()]).with_fine([fine()])
    assert len(notes.fine) == 1


def test_the_saved_chat_holds_no_code():
    graph = pair()
    graph.plans = [Plan(jobs=(job(),)), Plan()]
    final = run(graph)
    held = {name: value for name, value in final.items() if name != "result"}
    assert "return helper(x) * RATE" not in str(held) and A_CODE not in str(held)
    assert final["notes"].read == () and final["reach"] == ()


def test_every_node_of_the_graph_runs_in_some_situation(caplog):
    import logging

    from tests.unit.agent import test_graph as around

    caplog.set_level(logging.INFO, logger="labpilot.timing")
    around.test_a_big_pair_first_chooses_places_and_searches_inside_them()
    around.test_everything_asked_for_goes_over_all_files_without_the_agent()
    around.test_two_works_that_do_not_belong_together_stop_with_a_prepared_answer()
    around.test_a_skip_goes_on_without_a_reply()
    test_a_second_reader_checks_the_findings_once_in_every_mode()
    test_normal_always_thinks_again_after_it_has_seen_a_result()
    timings = [r.timing for r in caplog.records if r.name == "labpilot.timing"]
    ran = {timing["name"] for timing in timings if timing["kind"] == "step"}
    nodes = set(build_graph(Graph().parts()).get_graph().nodes)
    assert nodes - {"__start__", "__end__"} == ran


def test_the_need_of_the_fakes_is_a_question_about_both_works():
    assert Graph().need == Need(True, ("A", "B"), DIFFER)
