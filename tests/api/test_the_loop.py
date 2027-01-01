"""The model calls of the loop: which code a reader gets, what its prompt says, who
judges, and what the investigator reads."""

import threading
from dataclasses import replace

import pytest

from labpilot.agent import (
    BEST_TOKENS,
    BUGS,
    DIFFER,
    EXPLAIN,
    PROBABLE,
    PROVEN,
    RESULTS,
    STATEMENTS,
    Case,
    Chain,
    Claim,
    Finding,
    Fine,
    Job,
    Notes,
    Proof,
    StillReading,
    Turn,
    TurnError,
)
from labpilot.agent.finding import READERS_WHO_PROVE
from labpilot.api import belonging, job_code, planning, repeating, statements
from labpilot.api.belonging import not_about_the_question
from labpilot.api.completing import HEAD, completed
from labpilot.api.finding_lines import (
    AGAIN_LIST,
    OTHER_LIST,
    notebook_text,
    notes_text,
)
from labpilot.api.job_code import code_for
from labpilot.api.planning import make_planner
from labpilot.api.proving import make_finding_checker
from labpilot.api.repeating import find_repeats, new_jobs
from labpilot.api.second_look import SecondLook
from labpilot.api.start_facts import StartFacts
from labpilot.api.statements import IN_ONE_JOB, statement_jobs
from labpilot.api.tools.judging import Judges
from labpilot.api.working import (
    make_job_reader,
    make_suspect_judge,
)
from labpilot.llm import AllFreeTiersExhausted
from tests.fakes import A_CODE, B_CODE, FINE, NO_MORE_JOBS, FakeModel, work

A, B = work("A", {"a.py": A_CODE}), work("B", {"b.py": B_CODE})
PAIR = Case("why?", {"A": A, "B": B}, DIFFER)
ALONE = Case("is it right?", {"B": B}, BUGS)
WAY = Job("the rate", "Follow the rate to the result.")
DIFFERENT = {
    "a_line": "RATE = 0.1",
    "b_line": "RATE = 0.5",
    "what": "the rate",
    "how": "it learns faster",
    "effect": "changes",
}


def state(notes=None, **given):
    return {"notes": notes or Notes(), "reach": (), "wider": (), **given}


def nothing(work, queries, files):
    return ()


def reader(model, search=nothing):
    return make_job_reader(model, search)


# ---- which code


def big_case(functions=40):
    """One file in which every function takes about 3,000 tokens."""
    text = "\n\n".join(f"def f{n}():\n    '{'x' * 9000}'" for n in range(functions))
    return Case("why?", {"B": work("B", {"b.py": text})}, DIFFER)


def test_works_that_fit_are_shown_whole():
    assert code_for(state(), PAIR, WAY, nothing) == {"A": A.whole(), "B": B.whole()}


def test_what_a_reader_asked_for_stands_first_the_newest_before_the_older():
    """24 of 40 pieces that the agent opened never reached its next prompt (E19)."""
    case = big_case()
    b = case.works["B"]
    old, new, begin = (b.find(f"b.py::f{n}") for n in (31, 35, 7))
    job = Job("t", "x", places=(begin,), asked=(old, new))
    whole_file = state(Notes(open=b.whole()), reach=b.whole())
    shown = code_for(whole_file, case, job, nothing)["B"]
    assert shown[:3] == (new, old, begin)
    assert sum(map(b.cost, shown)) <= job_code.JOB_TOKENS


def test_a_search_by_the_words_of_the_job_fills_the_room_before_the_best_places():
    case = big_case()
    b = case.works["B"]
    asked = []

    def search(work, queries, files):
        asked.append(queries)
        return b.parts_at([b.find("b.py::f20")])[:1]

    best = tuple(b.find(f"b.py::f{n}") for n in range(5))
    shown = code_for(state(wider=best), case, WAY, search)["B"]
    assert asked == [["the rate. Follow the rate to the result."]]
    assert [place.name for place in shown[:3]] == ["f20", "f0", "f1"]


def test_the_reference_never_pushes_out_the_work_of_the_person():
    big = big_case().works["B"]
    case = Case("why?", {"A": work("A", big.files), "B": B}, DIFFER)
    shown = code_for(state(reach=case.works["A"].units_in("b.py")), case, WAY, nothing)
    assert shown["B"] == B.whole() and shown["A"]


# ---- one reading


def test_a_reader_gets_its_job_the_known_findings_and_all_the_code():
    model = FakeModel(report={"findings": [], "fine": [FINE], "need": []})
    report = reader(model)(state(), PAIR, WAY)
    (prompt,) = model.prompts_of("report")
    assert "Follow the rate to the result." in prompt and "(nothing yet)" in prompt
    assert "RATE = 0.1" in prompt and "THE CODE (all of it)" in prompt
    assert report.read == (*A.whole(), *B.whole()) and len(report.fine) == 1


def suspects(*names):
    rows = [{**DIFFERENT, "b_line": "RATE = 0.5", "what": name} for name in names]
    given = {"findings": rows, "fine": [], "need": []}
    return reader(FakeModel(report=given))(state(), ALONE, WAY).findings


def test_the_suspects_of_all_readers_are_judged_in_one_call_for_each_judge():
    """One call for each reader blocked the others: the strong account takes one call
    at a time (2026-12-31)."""
    real = {"n": 1, "example": "e", "reason": "r", "verdict": "real", "how": "worse"}
    judge = FakeModel(judge_suspects={"verdicts": [real, {**real, "n": 2}]})
    ask = make_suspect_judge(Judges([judge, judge]))
    kept, lost = ask(ALONE, suspects("one", "two"), B.whole())
    assert [one.what for one in kept] == ["one", "two"] and lost == 0
    assert len(judge.prompts_of("judge_suspects")) == 2


def test_a_suspect_that_no_judge_read_is_counted_and_never_shown():
    ask = make_suspect_judge(Judges([FakeModel()] * 2))
    assert ask(ALONE, suspects("one"), B.whole()) == ([], 1)


def test_a_reader_that_no_model_answers_gives_no_report():
    assert reader(FakeModel())(state(), PAIR, WAY) is None


def test_nobody_looks_for_mistakes_in_a_reference_or_in_an_explanation():
    assert not Case("how?", {"A": A}, EXPLAIN).looks_for_problems
    assert not Case("how?", {"A": A}, BUGS).looks_for_problems
    assert not Case("how?", {"B": B}, EXPLAIN).looks_for_problems
    assert ALONE.looks_for_problems and PAIR.looks_for_problems
    assert Case("which is better?", {"A": A, "B": B}, RESULTS).looks_for_problems


def test_a_reader_sees_what_the_judges_threw_out_already():
    model = FakeModel(report={"findings": [], "fine": [FINE], "need": []})
    notes = Notes().with_rejected(suspects("no real problem"))
    reader(model)(state(notes), ALONE, WAY)
    prompt = model.prompts_of("report")[0].split("JUDGED ALREADY, AND NO PROBLEM")[1]
    assert "no real problem" in prompt


def test_what_the_tools_said_stands_in_the_next_prompt():
    model = FakeModel(report={"findings": [], "fine": [FINE], "need": []})
    told = Job("t", "x", told=('"clip": nowhere in B (all of it was searched)',))
    reader(model)(state(), ALONE, told)
    assert "nowhere in B" in model.prompts_of("report")[0]


# ---- the investigator


def test_the_investigator_reads_the_notebook_and_no_code():
    model = FakeModel(plan_next=NO_MORE_JOBS)
    place = B.find("b.py::train")
    notes = Notes(
        jobs=(Job("the seed", "follow the seed", status="done", result="1 right"),),
        fine=(Fine("it multiplies", Proof(place, "return x * RATE")),),
        absent=("B: conf.yaml",),
    )
    turn = Turn(2, 3, 4, False, (place,), quiet=True)
    make_planner(model, StartFacts(None))(state(notes), ALONE, turn)
    (prompt,) = model.prompts_of("plan_next")
    for shown in ("the seed [done]", "it multiplies", "conf.yaml", "B b.py · train"):
        assert shown in prompt
    assert "round 2 of at most\n3" in prompt and "brought nothing new" in prompt
    assert "def train(x):" not in prompt


def test_an_empty_plan_is_refused_where_nothing_was_followed_and_the_next_is_asked():
    """All of them leave it empty: what they understood is kept, and code plans."""
    seen = []

    class Refused(FakeModel):
        def generate(self, prompt, *, problem_with=None, **given):
            seen.append(problem_with(super().generate(prompt, **given)))
            return super().generate(prompt, problem_with=problem_with, **given)

    for must in (True, False):
        turn = Turn(1, 3, 4, must, (), quiet=False)
        model = Refused(plan_next=NO_MORE_JOBS)
        notes = Notes().with_findings(found())
        plan = make_planner(model, StartFacts(None))(state(notes), ALONE, turn)
        assert plan.jobs == () and plan.chains[0].findings == (0,)
        said = "At least two jobs" in model.prompts_of("plan_next")[0]
        assert said is must
    assert "needs a job" in seen[0] and seen[1] is None


def test_when_nobody_takes_the_turn_the_loop_hears_it():
    turn = Turn(1, 3, 4, True, (), quiet=False)
    with pytest.raises(TurnError):
        make_planner(FakeModel(), StartFacts(None))(state(), ALONE, turn)


# ---- the statements of a paper

PAPER = work("A", {"paper.md": "# Method\n\nThe rate is 0.1. " + "Words. " * 60})
ON_PAPER = Case("why?", {"A": PAPER, "B": B}, DIFFER)
CLAIMS = tuple(Claim(f"rule {n}", "[paper.md]", "q") for n in range(20))
SCORE = Claim("accuracy is 0.9", "[paper.md]", "q", kind="result")


def in_the_order(monkeypatch, chance):
    class Answer:
        def __init__(self, value):
            self.value = value

    class Got:
        def __init__(self, asked):
            self.answers = {name: Answer(chance(int(name))) for name in asked}

    monkeypatch.setattr(statements, "decide_with", lambda m, t, asked, **k: Got(asked))


def test_the_statements_that_decide_the_question_are_checked_first(monkeypatch):
    in_the_order(monkeypatch, lambda n: n / 100)
    jobs = statement_jobs(state(claims=(*CLAIMS, SCORE)), ON_PAPER, 10)
    assert [job.made_by for job in jobs] == [STATEMENTS] * 2
    assert "- rule 19\n- rule 18" in jobs[0].text and "accuracy" not in jobs[0].text
    assert jobs[0].text.count("- rule") == IN_ONE_JOB and jobs[1].text.count("- r") == 2


def test_without_the_small_model_the_statements_keep_their_order(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(statements, "decide_with", nobody)
    (job,) = statement_jobs(state(claims=CLAIMS), ON_PAPER, 8)
    assert "- rule 0\n- rule 1" in job.text


def test_code_as_the_reference_has_no_statements():
    assert statement_jobs(state(claims=CLAIMS), PAIR, 8) == ()
    assert statement_jobs(state(claims=CLAIMS), Case("?", {"B": B}, BUGS), 8) == ()
    assert statement_jobs(state(claims=()), ON_PAPER, 8) == ()


# ---- the second reader


def found():
    given = {"findings": [DIFFERENT], "fine": [], "need": []}
    return reader(FakeModel(report=given))(state(), PAIR, WAY).findings


@pytest.mark.parametrize(
    ("verdict", "line", "sure", "effect"),
    [
        ("real", "", PROVEN, "changes"),
        ("small", "", PROVEN, "changes nothing"),
        ("not proven", "", PROVEN, "may change"),
        ("wrong", "return x * RATE", PROBABLE, "may change"),
        # "Wrong" without a line that is really there is only a doubt.
        ("wrong", "return 0", PROVEN, "may change"),
    ],
)
def test_the_second_reader_may_doubt_a_finding_and_never_deletes_it(
    verdict, line, sure, effect
):
    row = {"n": 1, "example": "e", "reason": "r", "line": line, "verdict": verdict}
    judge = FakeModel(check_findings={"verdicts": [row]})
    (one,) = make_finding_checker(judge)(PAIR, found())
    assert (one.sure, one.effect) == (sure, effect)
    assert ("doubts it: r" in one.how) == (sure == PROBABLE)


def test_a_silent_second_reader_changes_nothing():
    assert tuple(make_finding_checker(FakeModel())(PAIR, found())) == found()


def says(verdict, line="return x * RATE"):
    row = {"n": 1, "example": "e", "reason": "r", "line": line, "verdict": verdict}
    return FakeModel(check_findings={"verdicts": [row]})


@pytest.mark.parametrize(
    ("readers", "effect", "sure"),
    [
        (READERS_WHO_PROVE, "changes", PROVEN),
        (READERS_WHO_PROVE - 1, "changes", PROBABLE),
        # A judge denied it, or it needs a condition: never proven by numbers.
        (READERS_WHO_PROVE, "may change", PROBABLE),
    ],
)
def test_a_mistake_is_proven_when_enough_readers_saw_it_on_their_own(
    readers, effect, sure
):
    """The reader that checks is the same model that found it, so its "real" alone
    proves nothing."""
    one = replace(found()[0], sure=PROBABLE, readers=readers, effect=effect)
    (checked,) = make_finding_checker(says("real"))(PAIR, (one,))
    assert checked.sure == sure
    (checked,) = make_finding_checker(says("wrong"))(PAIR, (one,))
    assert checked.sure == PROBABLE


# ---- the notebook as text


def test_the_answer_reads_what_was_checked_what_is_missing_and_why_it_ended():
    place = B.find("b.py::train")
    notes = Notes(
        chains=(Chain("a higher rate, so it overshoots", (0,)),),
        fine=(Fine("it multiplies", Proof(place, "return x * RATE")),),
        absent=("B: conf.yaml",),
        missing="is the seed right",
        jobs=(Job("the rate", "x", status="done"), Job("the seed", "x")),
    ).with_findings(found())
    text = notes_text(notes.closed("the time was over"), lists=True)
    order = ["overshoots [findings 1]", "\nPROVEN\n", "it multiplies", "conf.yaml"]
    order.append("is the seed right")
    order += ["followed: the rate", "it ended because: the time was over", "the seed:"]
    places = [text.index(part) for part in order]
    assert places == sorted(places)


def test_the_notebook_of_the_investigator_says_what_each_job_brought():
    notes = Notes(jobs=(Job("the rate", "x " * 900, result="2 new finding(s)"),))
    text = notebook_text(notes)
    assert "- the rate [open]: " in text and "-> 2 new finding(s)" in text
    assert len(text) < 700


# ---- the second look, and what belongs to the question


def look_of(case, comparing=None, hunting=None, reach=()):
    look = SecondLook(comparing, hunting or FakeModel(), StartFacts(NoCopies()))
    look.start(state(reach=reach), case)
    look.start(state(reach=reach), case)  # the second call starts nothing
    return look.report(5)


class NoCopies:
    def copies(self, works):
        return ()

    def one_side(self, works):
        return ""


def test_the_second_look_compares_two_works_and_hunts_in_one():
    pair = FakeModel(list_differences={"differences": [DIFFERENT]})
    report = look_of(PAIR, comparing=pair)
    assert [one.what for one in report.findings] == ["the rate"]
    assert report.read == (*A.whole(), *B.whole())
    row = {"kind": "code", "line": "RATE = 0.5", "what": "w", "how": "h"}
    row["effect"] = "changes"
    report = look_of(ALONE, hunting=FakeModel(list_suspects={"suspects": [row]}))
    assert [(one.kind, one.what) for one in report.findings] == [("bug", "w")]


def test_a_silent_second_look_is_no_empty_one():
    assert look_of(PAIR) is None and look_of(ALONE) is None
    nothing_wrong = FakeModel(list_suspects={"suspects": []})
    assert look_of(ALONE, hunting=nothing_wrong).findings == ()


def test_nobody_waits_for_a_second_look_that_is_not_ready():
    ready = threading.Event()

    class Slow(FakeModel):
        def generate(self, prompt, **given):
            ready.wait(5)
            return super().generate(prompt, **given)

    model = Slow(list_suspects={"suspects": []})
    look = SecondLook(None, model, StartFacts(NoCopies()))
    look.start(state(), ALONE)
    look.start(state(), ALONE)  # every round calls it, and it begins once
    with pytest.raises(StillReading):
        look.report(0)
    ready.set()
    assert look.report(5).findings == () and len(model.prompts) == 1


def test_of_a_big_work_a_strong_model_reads_the_best_code_only():
    case = big_case()
    b = case.works["B"]
    best = tuple(b.find(f"b.py::f{n}") for n in (9, 3, 5, 7, 11, 13))
    alone = Case("?", {"B": b}, BUGS)
    hunting = FakeModel(list_suspects={"suspects": []})
    report = look_of(alone, hunting=hunting, reach=best)
    assert report.read[:2] == best[:2]
    assert sum(map(b.cost, report.read)) <= BEST_TOKENS


def sorting(monkeypatch, *chances):
    class Got:
        model = "m"
        answers = {f"b{n}": type("A", (), {"value": v}) for n, v in enumerate(chances)}

    monkeypatch.setattr(belonging, "decide_with", lambda *a, **k: Got)
    monkeypatch.setattr(belonging, "limits", lambda job, model: {"belongs": 0.2})


def two_findings(**given):
    (place,) = B.whole()
    fields = {"effect": "changes", "how": "h", "sure": PROVEN}
    one = Finding("bug", "one", b=Proof(place, "return x * RATE"), **fields)
    two = Finding("bug", "two", b=Proof(place, "RATE = 0.5 is set"), **fields)
    return Notes(findings=(one, two), **given)


def test_a_finding_about_something_else_is_set_aside_and_never_deleted(monkeypatch):
    sorting(monkeypatch, 0.9, 0.05)
    others = not_about_the_question(ALONE, two_findings())
    assert others == {1}
    text = notes_text(two_findings(), lists=True, others=others)
    assert text.index("PROVEN\n1. ") < text.index(OTHER_LIST) < text.index("2. ")
    answer = "It is `return x * RATE`."
    assert HEAD not in completed(answer, two_findings(), BUGS, (), others)
    assert HEAD in completed(answer, two_findings(), BUGS, ())


def test_the_word_of_the_investigator_counts_more_than_a_chance(monkeypatch):
    sorting(monkeypatch, 0.9, 0.05)
    tied = two_findings(chains=(Chain("two leads to it", (1,)),))
    assert not_about_the_question(ALONE, tied) == frozenset()


def test_a_sorting_that_leaves_nothing_or_that_nobody_made_is_not_used(monkeypatch):
    sorting(monkeypatch, 0.01, 0.01)
    assert not_about_the_question(ALONE, two_findings()) == frozenset()

    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(belonging, "decide_with", nobody)
    assert not_about_the_question(ALONE, two_findings()) == frozenset()


def test_the_slow_judge_reads_only_what_the_quick_one_did_not_throw_out():
    row = {"example": "e", "reason": "r"}
    quick = FakeModel(
        judge_suspects={
            "verdicts": [
                {**row, "n": 1, "verdict": "false"},
                {**row, "n": 2, "verdict": "real"},
            ]
        }
    )
    slow = FakeModel(judge_suspects={"verdicts": [{**row, "n": 1, "verdict": "real"}]})
    ask = make_suspect_judge(Judges([quick, slow]))
    kept, _ = ask(ALONE, suspects("wrong", "right"), B.whole())
    assert [(one.what, one.sure) for one in kept] == [("right", PROVEN)]
    (prompt,) = slow.prompts_of("judge_suspects")
    assert "right" in prompt.split("THE SUSPECTS")[1]
    assert "wrong It" not in prompt.split("THE SUSPECTS")[1]


def test_the_slow_judge_also_reads_what_the_quick_one_calls_on_purpose():
    row = {"example": "e", "reason": "r", "n": 1}
    quick = FakeModel(judge_suspects={"verdicts": [{**row, "verdict": "intended"}]})
    slow = FakeModel(judge_suspects={"verdicts": [{**row, "verdict": "real"}]})
    ask = make_suspect_judge(Judges([quick, slow]))
    kept, _ = ask(ALONE, suspects("a fallback"), B.whole())
    assert [(one.what, one.sure) for one in kept] == [("a fallback", PROBABLE)]


# ---- the same fact in other words


def repeating_chances(monkeypatch, **chances):
    class Got:
        model = "m"
        answers = {n: type("A", (), {"value": v}) for n, v in chances.items()}

    asked = []

    def decide(models, text, questions, **given):
        asked.append((text, questions))
        return Got

    monkeypatch.setattr(repeating, "decide_with", decide)
    monkeypatch.setattr(repeating, "limits", lambda job, model: {"repeats": 0.25})
    return asked


def test_the_small_model_is_asked_only_about_the_new_findings(monkeypatch):
    asked = repeating_chances(monkeypatch, r1=0.25, r2=0.24)
    one, two = two_findings().findings
    assert find_repeats((one, two, one), 1) == {1}
    ((text, questions),) = asked
    assert "1. one\n2. two\n3. one" in text and sorted(questions) == ["r1", "r2"]
    assert "finding 2 say" in str(questions["r1"])


def test_when_nobody_looks_for_repeats_all_findings_are_new(monkeypatch):
    def nobody(*args, **given):
        raise AllFreeTiersExhausted(())

    monkeypatch.setattr(repeating, "decide_with", nobody)
    assert find_repeats(two_findings().findings, 1) == frozenset()


def test_a_repeat_is_shown_as_one_and_is_no_further_problem_of_the_answer():
    notes = two_findings(repeats=(0,))
    text = notes_text(notes, lists=True)
    assert text.index("PROVEN\n2. ") < text.index(AGAIN_LIST) < text.index("1. (again)")
    added = completed("nothing", notes, BUGS, ())
    assert "- two." in added and "- one." not in added


def test_a_job_in_other_words_is_left_out_and_the_first_one_never(monkeypatch):
    asked = repeating_chances(monkeypatch, r1=0.9, r2=0.1)
    jobs = tuple(Job(name, "follow it") for name in ("one", "two", "three"))
    assert new_jobs(jobs, ()) == (jobs[0], jobs[2])
    assert "1. one: follow it\n2. two: follow it" in asked[0][0]
    asked = repeating_chances(monkeypatch, r1=0.1, r2=0.9)
    assert new_jobs(jobs[1:], jobs[:1]) == (jobs[1],) and sorted(asked[0][1]) == [
        "r1",
        "r2",
    ]
    assert new_jobs((), jobs) == ()


def test_only_one_more_model_is_asked_for_a_way_that_nobody_went(monkeypatch):
    """The second one may repeat too: then the plan stays without a job."""
    monkeypatch.setattr(planning, "new_jobs", lambda planned, given: ())
    said = []

    class Two(FakeModel):
        def generate(self, prompt, *, problem_with=None, **given):
            for _ in range(2):
                said.append(problem_with(super().generate(prompt, **given)))
            return super().generate(prompt, problem_with=problem_with, **given)

    way = {"title": "t", "job": "follow it", "begin": []}
    turn = Turn(3, 6, 5, True, (), quiet=False)
    model = Two(plan_next={**NO_MORE_JOBS, "jobs": [way, way]})
    plan = make_planner(model, StartFacts(None))(state(), ALONE, turn)
    assert "done before" in said[0] and said[1] is None
    assert plan.jobs == () and plan.repeated == 2


def test_a_judge_reads_the_code_of_b_for_what_b_does_not_do():
    line = {**DIFFERENT, "b_line": "", "what": "B sets no seed", "missing_in": "B"}
    given = {"findings": [line], "fine": [], "need": []}
    (absent,) = reader(FakeModel(report=given))(state(), PAIR, WAY).findings
    assert absent.missing == "B"
    row = {"example": "e", "reason": "r", "n": 1, "verdict": "real"}
    judge = FakeModel(judge_suspects={"verdicts": [row]})
    kept, _ = make_suspect_judge(Judges([judge]))(PAIR, (absent,), B.whole())
    assert [one.what for one in kept] == ["B sets no seed"]
    (prompt,) = judge.prompts_of("judge_suspects")
    assert "RATE = 0.5" in prompt and "a line of the reference, " in prompt
    # Of a big work it reads the first pieces that a reader had, and never nothing.
    big = big_case().works["B"]
    case = Case("why?", {"A": A, "B": big}, DIFFER)
    make_suspect_judge(Judges([judge]))(case, (absent,), big.units_in("b.py"))
    assert "def f0():" in judge.prompts_of("judge_suspects")[1]
