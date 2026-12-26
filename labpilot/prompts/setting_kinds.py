"""What kind of setting is it, and does it matter for the question? Small questions to a
decision model about the settings that CODE found to be different (M106).

The table of kinds also holds the sentence that says what such a setting changes. So a
finding that code makes has its "so what" without a model that writes.
"""

from __future__ import annotations

from collections.abc import Sequence

SETTING_KINDS_VERSION = 1

# kind -> (when it is the right one, what a difference in it changes; "" = no result).
SETTING_KINDS: dict[str, tuple[str, str]] = {
    "learning": (
        "How fast, how long or how often it learns, searches or updates: a step size, "
        "a schedule, a number of steps or epochs, a batch size, a start, an interval.",
        "It changes how fast, how long and how stably the work learns",
    ),
    "size": (
        "The size or the form of a model, a layer, a memory or a data structure.",
        "It changes how much the work can hold or represent",
    ),
    "brake": (
        "How strongly it is held back from learning by heart: decay, dropout, noise, "
        "augmentation, smoothing.",
        "It changes how strongly the work is held back from learning by heart",
    ),
    "data": (
        "Which data is used and how it is prepared: a share, a split, a limit, a "
        "normalization, a cut of the text, an image size.",
        "It changes the data that the work sees",
    ),
    "rule": (
        "A rule of the method or of the format: a threshold, a tolerance, a mode, a "
        "default of an option that decides what is computed, accepted or refused.",
        "It changes what the work computes, accepts or refuses",
    ),
    "measure": (
        "How a result is measured, averaged, chosen or reported.",
        "It changes how the result is measured",
    ),
    "seed": ("Only the start of the random numbers.", ""),
    "machine": (
        "Only how or where it runs: a device, workers, caches, compilation, speed.",
        "",
    ),
    "label": ("Only a name, a path, a text, a log, a picture or a help text.", ""),
}
SETTING_KIND = "What is the setting `{name}` of this work?"
SETTING_MATTERS = (
    "Can the different value of `{name}` be a reason for what the user asks about? "
    "A has {a}, B has {b}."
)
SETTING_MATTERS_YES = (
    "The setting belongs to the part that the question is about, and another value of "
    "it moves the results or the behaviour that the user sees."
)
SETTING_MATTERS_NO = (
    "It belongs to another part of the work, or no result that the user sees depends "
    "on it."
)
SETTING_NAMED = (
    "Does the list of findings name the setting `{name}` with its two values?"
)
SETTING_NAMED_YES = (
    "One finding says that this setting, also under another name, differs."
)
SETTING_NAMED_NO = "No finding of the list is about this setting."


def settings_text(question: str, about: str, found: Sequence[str]) -> str:
    listed = "\n".join(f"- {line}" for line in found) or "(nothing)"
    return (
        f"Two works are compared, A and B.\n{about.strip()}\n\n"
        f"The question of the user:\n{question.strip()}\n\n"
        f"The list of findings:\n{listed}"
    )
