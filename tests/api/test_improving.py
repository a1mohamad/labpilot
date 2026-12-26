"""The prompt optimizer (V55): small changes, the same meaning, and code checks it."""

import pytest

from labpilot.api.improving import improve_question
from labpilot.api.kept_facts import what_changed, with_code, without_code
from tests.fakes import FakeModel

DRAFT = "my loss is nan after 3 step i try smaller lr not help why"
GOOD = "My loss is NaN after 3 steps. I tried a smaller lr, but it did not help. Why?"


def improve(asked, question, history=(), last_answer="", **given):
    made = {"already_good": False, "question": question, **given}
    return improve_question(
        FakeModel(improve_question=made), asked, history, last_answer
    )


def test_a_better_wording_with_the_same_facts_is_kept():
    found = improve(DRAFT, GOOD)
    assert found.question == GOOD and found.changed and found.why == ""


def test_a_good_question_comes_back_letter_by_letter():
    asked = "How do I save a model in PyTorch?"
    found = improve(asked, "How can I save a PyTorch model?", already_good=True)
    assert found.question == asked and not found.changed


@pytest.mark.parametrize(
    ("asked", "new", "why"),
    [
        (DRAFT, GOOD.replace("3", "300"), "a number is lost: 3"),
        ("why is it slow", "Why is it slow with 8 workers?", "a number is new: 8"),
        ("is f1_score ok", "Is the metric ok?", "a name is lost"),
        ("my model is slow", "My ResNet50 model is slow. Why?", "a name is new"),
        ("i read https://a.b/c help", "I read a page. Help?", "a link is lost"),
        ("why is it slow", "Why is it slow? " + "Give reasons. " * 9, "it grew"),
        (
            "should i use early stopping for small networks",
            "Which optimizer is recommended when training transformers?",
            "words are the person's own",
        ),
    ],
)
def test_a_wording_that_lost_or_made_up_something_is_thrown_away(asked, new, why):
    found = improve(asked, new)
    assert found.question == asked and not found.changed and why in found.why


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("pytorch loss nan", "The PyTorch loss is NaN."),
        ("batchnorm or layernorm", "BatchNorm or LayerNorm?"),
        ("multi class f1", "Multi-class F1?"),
        ("10000 image 10% wrong", "10,000 images, 10 % wrong."),
        ("nan in resnet18", "NaN in ResNet18?"),
    ],
)
def test_a_corrected_spelling_is_no_new_name_and_no_new_number(old, new):
    assert what_changed(old, new) is None


def test_a_word_that_points_into_the_chat_may_get_its_name():
    chat = ["Is Adam or AdamW better for ViT-B16?"], "Both work with lr 0.001."
    asked = "what about second one"
    new = "What about AdamW for ViT-B16 with lr 0.001?"
    assert improve(asked, new, *chat).question == new
    assert improve(asked, new).why != ""


def test_a_piece_of_code_is_never_seen_or_changed_by_the_model():
    code = "```python\nfor x in y:\n  loss.backward()\n```"
    model = FakeModel(
        improve_question={"already_good": False, "question": "[CODE 1] Why is it slow?"}
    )
    found = improve_question(model, f"{code} why it slow")
    assert found.question == f"{code} Why is it slow?"
    assert "loss.backward" not in model.prompts[0][1]
    # Another "1" in the text is not the mark of the piece.
    lost = improve(f"{code} step 1 is slow", "Why is step 1 slow?")
    assert lost.question.startswith(code) and "piece of code" in lost.why


def test_marks_and_pieces_fit_together_again():
    text = "is `a()` before `b()` ?"
    marked, pieces = without_code(text)
    assert "`" not in marked and with_code(marked, pieces) == text


def test_a_question_that_nobody_can_know_brings_one_short_question():
    found = improve("lr?", "lr?", ask="What do you want to know about it?")
    assert found.question == "lr?" and found.ask.startswith("What do you want")


def test_when_no_model_answers_the_own_words_stay():
    found = improve_question(FakeModel(), DRAFT)
    assert found.question == DRAFT and not found.changed
