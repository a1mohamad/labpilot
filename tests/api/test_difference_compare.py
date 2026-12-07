"""Answer v2 in the API: the chosen files are read and compared (D146, D155)."""

import pytest

from labpilot.agent import COMPARE, Chosen, Difference, DifferencesError
from labpilot.api import difference_compare, difference_finder
from labpilot.llm import AllFreeTiersExhausted, LLMResult

FILES = {
    "A-1": {"ref/dqn.py": "GAMMA = 0.99\nLR = 0.0001\n", "ref/README.md": "# DQN"},
    "B-1": {
        "dqn.py": "GAMMA = 0.99\nLR = 0.00025\n",
        "util.py": "def log():\n    pass\n",
    },
}
ANSWER = (
    "1. Learning rate | A: 0.0001 in ref/dqn.py | B: 0.00025 in dqn.py\n"
    "Target update | A: every 1000 steps | B: never\n"
)
CHOSEN = Chosen("why lower?", named_a=("ref/dqn.py",), named_b=("dqn.py",))


class Client:
    def __init__(self, text=ANSWER, error=None):
        self.text, self.error, self.prompts = text, error, []

    def generate(self, prompt, *, max_tokens, **_):
        self.prompts.append(prompt)
        if self.error:
            raise self.error
        return LLMResult(text=self.text, model="m", tier=1)


@pytest.fixture(autouse=True)
def stored(monkeypatch):
    monkeypatch.setattr(
        difference_compare, "side_files", lambda conn, aid, error: FILES[aid]
    )


def test_each_answer_line_is_one_difference_placed_in_its_b_file():
    found, answered = difference_compare.run_compare(
        "conn", Client(), "A-1", "B-1", CHOSEN
    )

    assert answered
    assert [d.found_by for d in found] == [COMPARE, COMPARE]
    assert (
        found[0].text == "Learning rate. A: 0.0001 in ref/dqn.py. B: 0.00025 in dqn.py."
    )
    assert found[0].source == "dqn.py"
    assert found[1].source == ""  # no file named on that line


def test_the_prompt_holds_the_question_the_chosen_files_and_the_candidates():
    client = Client()

    difference_compare.run_compare("conn", client, "A-1", "B-1", CHOSEN)

    (prompt,) = client.prompts
    assert "The user asks: why lower?" in prompt
    assert "--- file ref/dqn.py ---" in prompt and "--- file dqn.py ---" in prompt
    assert "util.py ---" not in prompt  # not chosen
    assert "LR = 0.0001 (A L2) | LR = 0.00025 (B L2)" in prompt  # a candidate


def test_names_that_match_no_stored_file_ask_no_model():
    client = Client()
    nowhere = Chosen("q", named_a=("ghost.py",), named_b=("nn.Module",))

    found, answered = difference_compare.run_compare(
        "conn", client, "A-1", "B-1", nowhere
    )

    assert (found, answered, client.prompts) == ([], False, [])


def test_when_every_tier_fails_nothing_is_found_and_it_says_so():
    client = Client(error=AllFreeTiersExhausted(()))

    found, answered = difference_compare.run_compare(
        "conn", client, "A-1", "B-1", CHOSEN
    )

    assert (found, answered) == ([], False)


# ---- the finder: which steps run ------------------------------------------

OLD = Difference("differs", "from the audit", "[dqn.py]", "LR = 0.00025")
NEW = Difference("differs", "from compare", "dqn.py", "", found_by=COMPARE)


def finder(monkeypatch, compared, checked, merge=None):
    calls = []

    def fake_compare(conn, client, a, b, chosen):
        calls.append("compare")
        return compared

    def fake_audit_and_scan(conn, clients, a, b, facts):
        calls.append("audit and scan")
        return checked

    monkeypatch.setattr(difference_finder, "run_compare", fake_compare)
    monkeypatch.setattr(difference_finder, "audit_and_scan", fake_audit_and_scan)
    find = difference_finder.make_find_differences(
        "conn",
        audit="audit",
        scan="scan",
        judge_client="judge",
        merge=merge or (lambda lines: []),
        compare="compare",
    )
    return find, calls


def test_with_a_code_reference_the_comparison_replaces_the_audit(monkeypatch):
    find, calls = finder(monkeypatch, ([NEW], True), [OLD])

    assert find("A-1", "B-1", (), CHOSEN) == (NEW,)
    assert calls == ["compare"]


def test_with_facts_of_a_paper_both_run_and_the_merge_sees_both(monkeypatch):
    seen = []
    find, calls = finder(
        monkeypatch, ([NEW], True), [OLD], merge=lambda lines: seen.append(lines) or []
    )

    assert find("A-1", "B-1", ("a fact",), CHOSEN) == (NEW, OLD)
    assert calls == ["compare", "audit and scan"]
    assert len(seen[0]) == 2


def test_a_plan_that_chose_nothing_compares_the_old_way(monkeypatch):
    find, calls = finder(monkeypatch, ([NEW], True), [OLD])

    assert find("A-1", "B-1", ()) == (OLD,)
    assert calls == ["audit and scan"]


def test_a_comparison_no_tier_answered_falls_back_to_the_old_way(monkeypatch):
    find, calls = finder(monkeypatch, ([], False), [OLD])

    assert find("A-1", "B-1", (), CHOSEN) == (OLD,)
    assert calls == ["compare", "audit and scan"]


def test_when_nothing_answered_at_all_it_is_a_differences_error(monkeypatch):
    find, _ = finder(monkeypatch, ([], False), None)

    with pytest.raises(DifferencesError, match="no tier answered"):
        find("A-1", "B-1", (), CHOSEN)


def test_a_comparison_that_answered_is_kept_when_the_audit_did_not(monkeypatch):
    find, _ = finder(monkeypatch, ([NEW], True), None)

    assert find("A-1", "B-1", ("a fact",), CHOSEN) == (NEW,)
