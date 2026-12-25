"""What code knows before a model reads code (D174, D176, D199)."""

from labpilot.agent import Case, Notes
from labpilot.api.pieces import QuestionPieces, place_claims
from labpilot.api.start_facts import StartFacts, copied
from labpilot.api.tools.showing import within
from tests.fakes import work

SAME = "\n".join(f"value_{n} = compute({n})" for n in range(20))
CHANGED = SAME.replace("compute(3)", "compute(99)")


def pair(a, b):
    return {"A": work("A", a), "B": work("B", b)}


def facts(works, wants="differ"):
    start = StartFacts(QuestionPieces(None))
    return start.for_answer(Case("?", works, wants), Notes())


def test_a_pair_of_identical_files_is_the_same():
    works = pair({"m.py": SAME}, {"n.py": SAME})
    found = copied(QuestionPieces(None), works)
    assert found.same and found.places == ()


def test_a_changed_copy_gives_the_places_of_the_change_on_both_sides():
    works = pair({"m.py": SAME}, {"m.py": CHANGED})
    found = copied(QuestionPieces(None), works)
    assert not found.same and {place.side for place in found.places} == {"A", "B"}


def test_one_new_file_means_that_the_work_is_not_only_a_copy():
    new = "import os\n" * 12
    works = pair({"m.py": SAME}, {"m.py": CHANGED, "new.py": new})
    found = copied(QuestionPieces(None), works)
    assert found.places == () and "new files: 1 (new.py)" in found.line


def test_a_paper_is_never_checked_for_copies():
    works = pair({"paper.md": SAME}, {"paper.md": SAME})
    assert copied(QuestionPieces(None), works).line == ""


def test_the_settings_that_differ_and_the_reported_numbers_are_written_by_code():
    works = pair({"run.py": "RATE = 0.1\n# test f1 0.85"}, {"run.py": "RATE = 0.5"})
    text = facts(works)
    assert "RATE = 0.1 (A L1) | RATE = 0.5 (B L1)" in text and "test f1 0.85" in text


def test_a_fact_or_an_explanation_gets_no_table_of_differences():
    works = pair({"run.py": "RATE = 0.1"}, {"run.py": "RATE = 0.5"})
    assert "RATE" in facts(works)
    assert facts(works, "check") == "" == facts(works, "explain")


def test_only_the_files_of_the_places_are_compared_by_their_settings():
    a = {"run.py": "RATE = 1", "net_run.py": "SIZE = 1"}
    works = pair(a, {"run.py": "RATE = 2"})
    start = StartFacts(QuestionPieces(None))
    places = (works["A"].find("net_run.py"), works["B"].find("run.py"))
    assert "RATE" not in start.for_compare(works, places).split("ONLY ON ONE SIDE")[0]


def test_the_functions_of_a_big_class_are_shown_once_and_after_what_fits():
    body = "".join(
        f"    def f{n}(self):\n        return {'9' * 90}\n" for n in range(9)
    )
    works = pair(
        {"net.py": f"class Net:\n{body}", "rate.py": "RATE = 1"}, {"b.py": "z"}
    )
    a = works["A"]
    kept, left = within(works, (a.find("Net"), a.find("rate.py")), 120)
    assert [p.label for p in left] == ["A net.py · Net"]
    assert [p.label for p in kept][:2] == ["A rate.py", "A net.py · Net.f0"]
    assert sum(a.cost(p) for p in kept) <= 120
    assert len(kept) == len(set(kept)) > 2


def test_what_does_not_fit_is_left_out_and_a_smaller_piece_after_it_still_fits():
    works = pair({"big.py": "x" * 900, "small.py": "y"}, {"b.py": "z"})
    kept, left = within(works, works["A"].whole(), 50)
    assert [p.source for p in kept] == ["small.py"]
    assert [p.source for p in left] == ["big.py"]


def test_a_claim_is_placed_by_the_first_words_of_its_quote():
    from labpilot.agent import Claim

    files = {"p.md": "# Title\n\nWe use  Adam\nwith a step of 0.1."}
    claims = [
        Claim("Adam", "[p.md · part 1]", "We use Adam"),
        Claim("lost", "[p.md · part 1]", "We use SGD"),
        Claim("other file", "[q.md · part 1]", "We use Adam"),
    ]
    assert place_claims(claims, files) == (("Adam", "p.md", 3, 3),)


def test_the_facts_of_a_big_pair_are_about_the_files_under_investigation():
    a = {"dqn.py": "RATE = 1", "ppo.py": "CLIP = 1"}
    works = pair(a, {"dqn.py": "RATE = 2", "ppo.py": "CLIP = 2"})
    start, case = StartFacts(QuestionPieces(None)), Case("?", works, "differ")
    notes = Notes(open=(works["A"].find("dqn.py"), works["B"].find("dqn.py")))
    text = start.for_answer(case, notes)
    assert "RATE = 1" in text and "CLIP" not in text
    assert "CLIP" in start.for_answer(case, Notes())


def test_the_agent_sees_the_names_inside_the_files_under_investigation():
    code = {"net.py": "class Net:\n    pass", "other.py": "class Other:\n    pass"}
    works = pair({"a.py": "x = 1"}, code)
    notes = Notes(open=(works["B"].find("net.py"),))
    text = StartFacts(QuestionPieces(None)).for_turns(Case("?", works), notes)
    assert "net.py: Net" in text and "Other" not in text and "other.py" in text


def test_a_setting_outside_the_pieces_can_still_be_a_finding_with_a_proof():
    # Held-out pair BG1: code knew epochs 90 and 300, and no answer could say it.
    options = (
        "def options(p):\n    p.add_argument('--epochs', default={})\n    return p"
    )
    train = "\n\n\ndef train(epochs):\n    return epochs\n"
    a, b = (options.format(n) + train for n in (90, 300))
    works = pair({"train.py": a}, {"train.py": b})
    places = (works["A"].find("train"), works["B"].find("train"))
    hints = StartFacts(QuestionPieces(None)).for_compare(works, places)
    line = "p.add_argument('--epochs', default=300)"
    assert f"(B: `{line}`)" in hints
    proof = works["B"].proof(line, (places[1],))
    assert proof.place.name == "options"


def test_a_file_that_only_the_reference_has_is_a_difference():
    # Every file of B is a copy, but B left one out: "there is nothing to compare" was
    # said without a look at it (2026-12-25).
    flip = "def flip(x):\n    return x[::-1]\n"
    works = pair({"m.py": SAME, "augment.py": flip}, {"m.py": SAME})
    found = copied(QuestionPieces(None), works)
    assert not found.same and "only in A: 1 (augment.py)" in found.line


def test_a_readme_or_a_second_copy_that_only_the_reference_has_is_no_difference():
    a = {"m.py": SAME, "old/m.py": SAME, "README.md": "words", "pkg/__init__.py": ""}
    found = copied(QuestionPieces(None), pair(a, {"m.py": SAME}))
    assert found.same and "only in A" not in found.line


def test_a_changed_copy_names_the_file_it_left_out():
    works = pair({"m.py": SAME, "augment.py": "x = 1"}, {"m.py": CHANGED})
    found = copied(QuestionPieces(None), works)
    assert found.places and "only in A: 1 (augment.py)" in found.line
