"""The tools of the agent that ask a model, with prepared answers (D173, D199)."""

import psycopg
import pytest

from labpilot.agent import (
    ANALYZE,
    BEST_TOKENS,
    BUG_CHECK,
    COMPARE,
    PROVEN,
    Action,
    Case,
)
from labpilot.agent.finding import PROBABLE
from labpilot.api.tools import BugCheckTool, CompareTool, ResultsTool, SearchTool
from labpilot.api.tools import search as search_module
from labpilot.api.tools.compare import SIDE_TOKENS
from labpilot.prompts.compare import ALL_SHOWN
from labpilot.store import ConnectionFailed
from labpilot.tokens import estimate_tokens
from tests.fakes import A_CODE, B_CODE, FakeModel, work

A, B = work("A", {"a.py": A_CODE}), work("B", {"b.py": B_CODE})
CASE = Case("why?", {"A": A, "B": B})
RATE = {
    "a_piece": 1,
    "a_line": "RATE = 0.1",
    "b_piece": 1,
    "b_line": "RATE = 0.5",
    "what": "the rate",
    "how": "it learns faster",
    "effect": "changes",
}
SUSPECT = {
    "kind": "logic",
    "piece": 1,
    "line": "return x * RATE",
    "what": "it multiplies",
    "how": "wrong",
    "effect": "changes",
}
WHOLE = Action(COMPARE, places=(*A.whole(), *B.whole()))
CHECK = Action(BUG_CHECK, places=B.whole())


def compare(model, action=WHOLE, case=CASE):
    return CompareTool(model, lambda works, places: "HINT").run(action, case)


def check(model, action=CHECK, case=CASE):
    return BugCheckTool((model,), (model, model)).run(action, case)


# ---- compare


def test_two_readings_look_at_the_same_pieces_and_a_repeat_stays_for_the_notes():
    model = FakeModel(list_differences={"differences": [RATE]})
    look = compare(model)
    prompts = model.prompts_of("list_differences")
    assert len(prompts) == 2 and prompts[0] != prompts[1]
    assert all("RATE = 0.1" in p and "RATE = 0.5" in p and "HINT" in p for p in prompts)
    assert look.findings[0].sure == PROVEN and not look.failed


def test_no_difference_is_a_result_and_not_a_failure():
    look = compare(FakeModel(list_differences={"differences": []}))
    assert look.findings == () and not look.failed
    assert "no difference(s)" in look.line


def test_when_no_model_answers_the_comparison_failed_and_says_so():
    look = compare(FakeModel())
    assert look.failed and "no model answered" in look.line


def test_one_reading_that_fails_keeps_the_other_and_is_named():
    answers = [{"differences": [RATE]}, None]
    look = compare(FakeModel(list_differences=lambda prompt: answers.pop(0)))
    assert len(look.findings) == 1 and look.failed and "did not work" in look.line


BEHAVIOUR = "only BEHAVIOUR"
LINES = {"a_line": "return x * RATE", "b_line": "def train(x):"}
SECOND = {**RATE, **LINES, "what": "the order"}


def with_strong(quick, strong, *, copy=False):
    tool = CompareTool(
        quick,
        lambda works, places: "",
        strong=strong,
        changed_copy=lambda works: copy,
    )
    return tool.run(WHOLE, CASE)


def test_a_strong_model_reads_the_behaviour_too_and_the_lists_are_joined():
    """In a race the quick model was always first, and the better list was lost."""
    quick = FakeModel(list_differences={"differences": [RATE]})
    strong = FakeModel(list_differences={"differences": [SECOND]})
    look = with_strong(quick, strong)
    assert {f.what for f in look.findings} == {"the rate", "the order"}
    assert look.findings[0].what == "the order"
    assert strong.prompts_of("list_differences") == [
        prompt for prompt in quick.prompts_of("list_differences") if BEHAVIOUR in prompt
    ]


def test_a_strong_model_that_says_nothing_does_not_make_the_check_fail():
    quick = FakeModel(list_differences={"differences": [RATE]})
    look = with_strong(quick, FakeModel())
    assert len(look.findings) == 2 and not look.failed


def test_a_reading_that_only_the_strong_model_did_has_worked():
    def only_settings(prompt):
        return None if BEHAVIOUR in prompt else {"differences": [RATE]}

    strong = FakeModel(list_differences={"differences": [SECOND]})
    look = with_strong(FakeModel(list_differences=only_settings), strong)
    assert len(look.findings) == 2 and not look.failed


def test_a_changed_copy_needs_no_strong_reader():
    """Code shows its changed lines, and up to four groups would wait for one model."""
    strong = FakeModel(list_differences={"differences": []})
    quick = FakeModel(list_differences={"differences": [RATE]})
    look = with_strong(quick, strong, copy=True)
    assert strong.prompts == [] and len(look.findings) == 2


def test_the_strong_model_reads_only_the_best_places_of_a_big_pair():
    """More code makes it slower, and the best 12,000 tokens were enough (M131)."""
    body = "x" * 4_000
    files = {"big.py": "\n".join(f"def f{n}():\n    '{body}'" for n in range(30))}
    works = {"A": A, "B": work("B", files)}
    best_first = works["B"].units_in("big.py")[::-1]
    quick, strong = (FakeModel(list_differences={"differences": []}) for _ in range(2))
    tool = CompareTool(quick, lambda works, places: "", strong=strong)
    action = Action(COMPARE, places=(*A.whole(), *best_first))
    look = tool.run(action, Case("why?", works))
    ((_, few),), (_, many) = strong.prompts, quick.prompts[0]
    assert "def f29()" in few and "def f15()" not in few
    assert "def f29()" in many and "def f15()" in many
    assert estimate_tokens(few) < BEST_TOKENS + 4_000 < estimate_tokens(many)
    assert "RATE = 0.1" in few and not look.failed


def test_the_strong_model_never_reads_a_pair_with_an_empty_side():
    """A long script without functions is over its limit, and nothing in it can be
    opened alone. With no code of B it would write that B never does a thing."""
    script = "\n".join(f"step_{n} = {n}  # {'x' * 60}" for n in range(700))
    works = {"A": work("A", {"a.py": A_CODE * 1_500}), "B": work("B", {"b.py": script})}
    assert BEST_TOKENS < works["B"].tokens < SIDE_TOKENS
    quick, strong = (FakeModel(list_differences={"differences": []}) for _ in range(2))
    tool = CompareTool(quick, lambda works, places: "", strong=strong)
    places = (works["A"].units_in("a.py")[0], *works["B"].whole())
    tool.run(Action(COMPARE, places=places), Case("why?", works))
    ((_, prompt),) = strong.prompts
    assert "step_699 = 699" in prompt and "def train(x):" in prompt


def test_a_small_pair_is_said_to_be_shown_whole():
    model = FakeModel(list_differences={"differences": []})
    compare(model)
    assert ALL_SHOWN in model.prompts[0][1]


def test_chosen_files_of_a_big_work_are_never_sent_whole():
    # D174, an invariant: a side never costs more than its limit.
    big = "\n".join(f"def f{n}():\n    return '{'x' * 900}'" for n in range(200))
    works = {"A": A, "B": work("B", {"big.py": big, "small.py": "x = 1\n"})}
    model = FakeModel(list_differences={"differences": []})
    action = Action(COMPARE, places=(*A.whole(), *works["B"].whole()))
    look = compare(model, action, Case("why?", works))
    for _, prompt in model.prompts:
        assert "x = 1" in prompt and "def f199()" not in prompt
        assert estimate_tokens(prompt) < 2 * SIDE_TOKENS
    assert "not read whole, too big: big.py" in look.line


def test_a_place_that_is_too_big_is_opened_from_the_inside():
    # A model named a whole notebook, and the first round compared nothing at all.
    big = "\n".join(f"def f{n}():\n    return '{'x' * 900}'" for n in range(200))
    works = {"A": A, "B": work("B", {"big.py": big})}
    action = Action(COMPARE, places=(*A.whole(), *works["B"].whole()))
    model = FakeModel(
        list_differences={"differences": []}, list_suspects={"suspects": []}
    )
    compare(model, action, Case("why?", works))
    check(model, Action(BUG_CHECK, places=works["B"].whole()), Case("ok?", works))
    assert len(model.prompts) == 3
    assert all("def f0()" in prompt for _, prompt in model.prompts)


def test_the_agent_names_places_and_a_wrong_name_costs_no_call():
    model = FakeModel(list_differences={"differences": []})
    named = Action(COMPARE, a=("a.py::train",), b=("b.py::train",))
    assert "A a.py · train" in compare(model, named).line
    model.prompts.clear()
    look = compare(model, Action(COMPARE, a=("gone.py",), b=("b.py",)))
    assert "a place was not found" in look.line and model.prompts == []


def test_one_work_cannot_be_compared():
    look = compare(FakeModel(), case=Case("?", {"B": B}))
    assert "no two works" in look.line


# ---- bug check


def test_a_suspect_that_both_judges_confirm_is_a_finding():
    votes = {"verdicts": [{"n": 1, "reason": "r", "verdict": "real"}]}
    model = FakeModel(list_suspects={"suspects": [SUSPECT]}, judge_suspects=votes)
    look = check(model)
    assert [f.sure for f in look.findings] == [PROVEN]
    assert len(model.prompts_of("judge_suspects")) == 2


def test_a_suspect_that_the_judge_calls_false_never_reaches_the_notes():
    votes = {"verdicts": [{"n": 1, "reason": "r", "verdict": "false"}]}
    model = FakeModel(list_suspects={"suspects": [SUSPECT]}, judge_suspects=votes)
    look = check(model)
    assert look.findings == () and not look.failed
    assert "0 confirmed by the judge" in look.line


def test_without_a_judge_a_suspect_is_not_shown_and_the_check_failed():
    look = check(FakeModel(list_suspects={"suspects": [SUSPECT]}))
    assert look.findings == () and look.failed and "no judge answered" in look.line


def test_a_work_with_nothing_wrong_costs_no_judge():
    model = FakeModel(list_suspects={"suspects": []})
    look = check(model)
    assert "nothing wrong was found" in look.line and not look.failed
    assert model.prompts_of("judge_suspects") == []


def test_a_reference_is_never_checked_for_bugs():
    model = FakeModel()
    look = check(model, Action(BUG_CHECK, a=("a.py",)), Case("?", {"A": A}))
    assert "no work of the person" in look.line and model.prompts == []


# ---- search


def test_a_search_looks_inside_the_named_files_and_opens_whole_functions(monkeypatch):
    asked = {}

    def found(conn, one, queries, *, sources, limit):
        asked.update(side=one.side, queries=queries, sources=sources)
        return one.chunks

    monkeypatch.setattr(search_module, "search_side", found)
    look = SearchTool(None).run(Action("search", b=("b.py::train",), text="rate"), CASE)
    assert asked == {"side": "B", "queries": ["rate"], "sources": ["b.py"]}
    assert look.places and "A:" not in look.line


def test_a_search_that_finds_nothing_says_so(monkeypatch):
    monkeypatch.setattr(search_module, "search_side", lambda *a, **k: ())
    look = SearchTool(None).run(Action("search", text="rate"), CASE)
    assert "nothing found in A" in look.line and "nothing found in B" in look.line
    assert look.places == () and not look.failed


# ---- analyze results

REPORT = {"A": work("A", {"p.md": "test F1: 0.85"}), "B": work("B", {"b.py": B_CODE})}


def numbers(side="A"):
    line = {"side": side, "line": "test F1: 0.85", "metric": "F1", "value": "0.85"}
    return {"numbers": [{**line, "data": "test"}]}


def test_the_results_name_the_side_that_reports_nothing():
    look = ResultsTool(FakeModel(list_numbers=numbers())).run(
        Action(ANALYZE), Case("?", REPORT)
    )
    assert "1 number(s); B reports none" in look.line
    assert "F1 = 0.85 on test data" in look.findings[0].what


def test_the_log_of_a_notebook_is_sent_without_its_noise():
    log = "\n".join(
        f"Epoch {n}/20\n\x1b[1m9/9\x1b[0m \u2501\u2501 1s - auc: 0.9{n}\n"
        f"2026-01-22 01:06:39.331904: W tsl/bfc.cc:382] Garbage collection\n\n"
        f"9/9 2s - auc: 0.9{n} - val_auc: 0.8{n}"
        for n in range(20)
    )
    b = work(
        "B", {"n.ipynb": f"# %% cell 1 [code] run 1\nfit()\n# --- output ---\n{log}"}
    )
    model = FakeModel(list_numbers={"numbers": []})
    ResultsTool(model).run(Action(ANALYZE), Case("which is better?", {"B": b}))
    (prompt,) = model.prompts_of("list_numbers")
    assert "Epoch 19/20\n9/9 2s - auc: 0.919 - val_auc: 0.819" in prompt
    assert "Garbage" not in prompt and "\x1b" not in prompt and "\u2501" not in prompt


def test_works_without_numbers_cost_no_model_call():
    model = FakeModel()
    look = ResultsTool(model).run(Action(ANALYZE), CASE)
    assert "no numbers are reported in A or B" in look.line
    assert model.prompts == [] and not look.failed


def test_numbers_that_no_model_could_read_are_a_failure_and_not_nothing():
    look = ResultsTool(FakeModel()).run(Action(ANALYZE), Case("?", REPORT))
    assert look.failed


def test_the_judge_reads_the_functions_that_the_suspicious_code_uses():
    code = {
        "gen.py": "class G:\n    def l(self, x):\n        return x.format(**self.d)\n",
        "draft.py": "def required(self):\n    self.l('set({required})')\n",
        "other.py": "def far_away():\n    return 0\n",
    }
    b = work("B", code)
    suspect = {**SUSPECT, "line": "self.l('set({required})')"}
    verdict = {"n": 1, "example": "e", "reason": "r", "verdict": "false"}
    model = FakeModel(
        list_suspects={"suspects": [suspect]}, judge_suspects={"verdicts": [verdict]}
    )
    action = Action(BUG_CHECK, places=(b.find("draft.py::required"),))
    look = check(model, action, Case("ok?", {"B": b}))
    prompts = model.prompts_of("judge_suspects")
    # The first judge calls it false, so the second one, a slow account, is not asked.
    assert look.findings == () and len(prompts) == 1
    assert all("x.format(**self.d)" in p and "far_away" not in p for p in prompts)
    (found_by,) = model.prompts_of("list_suspects")
    assert "x.format(**self.d)" not in found_by


def many_suspects(count: int):
    code = "\n\n".join(f"def f{n}(x):\n    return x / {n}" for n in range(count))
    lines = [
        {**SUSPECT, "line": f"return x / {n}", "what": f"w{n}"} for n in range(count)
    ]
    return work("B", {"b.py": code}), {"suspects": lines}


def says_real(prompt: str) -> dict:
    """Every suspect of this call is real."""
    count = prompt.split("=== THE SUSPECTS ===")[1].count(" It changes: ")
    one = {"example": "e", "reason": "r", "verdict": "real"}
    return {"verdicts": [{"n": n + 1, **one} for n in range(count)]}


def test_many_suspects_are_judged_in_groups_and_each_keeps_its_own_verdict():
    # With 18 suspects in one call both judges ran out of time and all were lost.
    b, found = many_suspects(14)
    model = FakeModel(list_suspects=found, judge_suspects=says_real)
    look = check(model, Action(BUG_CHECK, places=b.whole()), Case("ok?", {"B": b}))
    assert len(model.prompts_of("judge_suspects")) == 3 * 2
    assert [f.what for f in look.findings] == [f"w{n}" for n in range(14)]
    assert {f.sure for f in look.findings} == {PROVEN} and not look.failed


def test_a_group_without_a_judge_is_not_checked_and_the_others_stay():
    b, found = many_suspects(8)

    def second_group_fails(prompt):
        return None if "w7" in prompt else says_real(prompt)

    model = FakeModel(list_suspects=found, judge_suspects=second_group_fails)
    look = check(model, Action(BUG_CHECK, places=b.whole()), Case("ok?", {"B": b}))
    assert len(look.findings) == 6 and look.failed
    assert "2 without a judge (NOT checked)" in look.line


def test_one_judge_alone_proves_nothing():
    one = FakeModel(list_suspects={"suspects": [SUSPECT]}, judge_suspects=says_real)
    tool = BugCheckTool((one,), (one, FakeModel()))
    (kept,) = tool.run(CHECK, CASE).findings
    assert kept.sure == PROBABLE


def test_a_suspect_that_every_judge_skipped_is_told_as_not_checked():
    b, found = many_suspects(2)
    first = {"n": 1, "example": "e", "reason": "r", "verdict": "real"}
    model = FakeModel(list_suspects=found, judge_suspects={"verdicts": [first]})
    look = check(model, Action(BUG_CHECK, places=b.whole()), Case("ok?", {"B": b}))
    assert len(look.findings) == 1 and look.failed
    assert "1 without a judge (NOT checked)" in look.line


LINE = work("B", {"b.txt": "word " * 20_000})


@pytest.mark.parametrize(
    "look",
    [
        lambda: compare(FakeModel(), Action(COMPARE, places=A.whole())),
        lambda: compare(FakeModel(), Action(COMPARE, a=("gone.py",), b=("b.py",))),
        lambda: compare(
            FakeModel(),
            Action(COMPARE, places=(*A.whole(), *LINE.whole())),
            Case("?", {"A": A, "B": LINE}),
        ),
        lambda: check(FakeModel(), Action(BUG_CHECK, b=("gone.py",))),
        lambda: check(
            FakeModel(), Action(BUG_CHECK, places=LINE.whole()), Case("?", {"B": LINE})
        ),
    ],
    ids=["no code of B", "a wrong name", "too big", "a wrong bug place", "too big B"],
)
def test_a_check_that_read_nothing_failed_and_is_not_nothing_found(look):
    assert look().failed


@pytest.mark.parametrize(
    "error", [ConnectionFailed("gone"), psycopg.OperationalError("gone")]
)
def test_a_search_without_the_database_is_a_failed_look_and_not_the_end(
    monkeypatch, error
):
    def broken(*args, **kwargs):
        raise error

    monkeypatch.setattr(search_module, "search_side", broken)
    look = SearchTool(None).run(Action("search", b=("b.py",), text="rate"), CASE)
    assert look.failed and "rate" in look.line


def test_two_readers_find_more_and_each_suspect_is_judged_once():
    b, found = many_suspects(3)
    first, second = found["suspects"][:2], found["suspects"][1:]
    judge = FakeModel(judge_suspects=says_real)
    readers = [FakeModel(list_suspects={"suspects": s}) for s in (first, second)]
    tool = BugCheckTool(readers, (judge, judge))
    look = tool.run(Action(BUG_CHECK, places=b.whole()), Case("ok?", {"B": b}))
    assert [f.what for f in look.findings] == ["w0", "w1", "w2"] and not look.failed


def test_when_the_strong_reader_is_silent_the_quick_one_still_counts():
    """In 6 of 11 saved checks nobody answered in 100 seconds, and nothing was read."""
    b, found = many_suspects(1)
    judge = FakeModel(judge_suspects=says_real)
    tool = BugCheckTool([FakeModel(), FakeModel(list_suspects=found)], (judge, judge))
    look = tool.run(Action(BUG_CHECK, places=b.whole()), Case("ok?", {"B": b}))
    assert len(look.findings) == 1 and not look.failed
    silent = BugCheckTool([FakeModel(), FakeModel()], (judge, judge))
    assert silent.run(Action(BUG_CHECK, places=b.whole()), Case("ok?", {"B": b})).failed


def test_a_check_says_which_places_it_read_and_a_silent_one_read_nothing():
    """The loop may not end while chosen code was read by nobody, so it must know."""
    work_b = CASE.works["B"]
    assert set(check(FakeModel(list_suspects={"suspects": []})).read) <= {
        place for source in work_b.files for place in work_b.units_in(source)
    } | set(work_b.whole())
    assert check(FakeModel(list_suspects={"suspects": []})).read
    assert check(FakeModel()).read == ()


def test_a_comparison_says_which_places_of_both_sides_it_read():
    look = compare(FakeModel(list_differences={"differences": []}))
    assert {place.side for place in look.read} == {"A", "B"}
    assert compare(FakeModel()).read == ()
