from labpilot.agent.action import TEXT_SEARCH, Action
from labpilot.agent.place import Place
from labpilot.agent.tools.contracts import Case, Look
from labpilot.agent.work import Work
from labpilot.retrieval import text_search

# The code around the first hits is opened: the function, or a part of a long one.
OPENED_A_SIDE = 2
OPEN_TOKENS = 1_500


class TextSearchTool:
    """Every place with an exact text, on the whole side (no model).

    It is the only tool that may say "this work does not have it": it read all of it.
    """

    name = TEXT_SEARCH

    def run(self, action: Action, case: Case) -> Look:
        if not action.text.strip():
            return Look("text_search: no text was given")
        # Named places only say which side is meant; the whole side is searched.
        sides = [
            side
            for side, named in (("A", action.a), ("B", action.b))
            if named or not (action.a or action.b)
        ]
        lines: list[str] = []
        opened: list[Place] = []
        for side in sides:
            work = case.works.get(side)
            if work is not None:
                line, places = _on_side(work, action.text)
                lines.append(line)
                opened += places
        return Look(f'"{action.text.strip()}": ' + "; ".join(lines), tuple(opened))


def _nowhere(work: Work) -> str:
    if work.lines_missing:
        return (
            f"not found in {work.side}, but {work.lines_missing} of its lines are "
            f"missing here, so this does not show that {work.side} never has it"
        )
    return f"nowhere in {work.side} (all of it was searched)"


def _on_side(work: Work, wanted: str) -> tuple[str, list[Place]]:
    hits = text_search(work.files, wanted)
    if hits.nothing:
        return _nowhere(work), []
    places = [work.around(hit.source, hit.line, hit.line) for hit in hits.shown]
    shown = "; ".join(
        f"{place.source} · {place.name or 'top level'}: `{hit.text}`"
        for place, hit in zip(places, hits.shown, strict=True)
    )
    more = f" and {hits.not_shown} more not shown" if hits.not_shown else ""
    near = [work.piece_at(hit.source, hit.line, OPEN_TOKENS) for hit in hits.shown]
    line = f"{work.side} has {hits.places} place(s) in {hits.files} file(s): {shown}"
    return line + more, list(dict.fromkeys(near))[:OPENED_A_SIDE]
