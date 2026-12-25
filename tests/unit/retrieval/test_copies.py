from labpilot.retrieval import CHANGED, IDENTICAL, NEW, check_copies

BASE = "\n".join(f"value_{n} = compute({n})" for n in range(20))


def one(a, b):
    found = check_copies(a, b)
    assert len(found) == 1
    return found[0]


def test_the_same_text_is_identical_whatever_its_name():
    found = one({"old.py": BASE}, {"new.py": BASE + "\n"})
    assert (found.kind, found.a_source) == (IDENTICAL, "old.py")


def test_a_changed_copy_gives_the_changed_places_on_both_sides():
    changed = BASE.replace("compute(3)", "compute(99)")
    found = one({"m.py": BASE}, {"m.py": changed})
    assert found.kind == CHANGED
    assert [(c.a_start, c.a_end, c.b_start, c.b_end) for c in found.changes] == [
        (4, 4, 4, 4)
    ]


def test_a_removed_line_has_no_place_in_b():
    shorter = BASE.replace("value_5 = compute(5)\n", "")
    (change,) = one({"m.py": BASE}, {"m.py": shorter}).changes
    assert (change.a_start, change.b_start, change.b_end) == (6, 0, 0)


def test_other_code_is_new_and_so_is_a_tiny_file():
    assert one({"m.py": BASE}, {"n.py": "import os\n" * 12}).kind == NEW
    assert one({"m.py": BASE}, {"n.py": "value_1 = compute(1)"}).kind == NEW


def test_the_best_match_wins_over_the_first_file():
    other = "\n".join(f"other_{n} = {n}" for n in range(20))
    changed = BASE.replace("compute(3)", "compute(99)")
    assert one({"a.py": other, "z.py": BASE}, {"b.py": changed}).a_source == "z.py"
