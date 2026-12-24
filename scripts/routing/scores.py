"""The strength of a model from Artificial Analysis (https://artificialanalysis.ai).

THEIR SCORES ARE THEIRS, AND THIS REPOSITORY IS PUBLIC. So no score leaves this file:
not in a file, a log, an error or a pull request. What goes out is only our own 1 to 5,
with the words "based on Artificial Analysis". That number is made by us, and it is not
their opinion. Without ARTIFICIAL_ANALYSIS_API_KEY the job works on without this file.

    GET /api/v2/language/models/free   header x-api-key, `page` (200 models a page)
    100 requests in 24 hours; the job needs one a page, about 5 a week.

`null` means "not measured", never 0. The effort (how long a model thinks) stands in the
name, "GLM-5.3 (Max)", and moves the score a lot. So the row of the effort that WE send
is taken. Many models have only a "Max" row: that number is too good for us, and it is
made smaller first (TOO_GOOD).
"""

from __future__ import annotations

import os
import re
import time
from dataclasses import dataclass, field

import requests

from scripts.routing.names import clean, dotted, without_date

KEY = "ARTIFICIAL_ANALYSIS_API_KEY"
URL = "https://artificialanalysis.ai/api/v2/language/models/free"
SOURCE = "based on Artificial Analysis"
INDEX = "artificial_analysis_intelligence_index"
MOST_PAGES = 20

# The borders between our strengths, set on 2026-12-24 for ONE version of their index.
# Between 5 and 4: halfway between the models of names.py that we know well, after
# TOO_GOOD. The three lower ones are less sure: few of our weak models have a number in
# this version, so older numbers were moved down a little by hand. When the version
# changes, all scores move, so nothing is read from them until a person has set the
# borders again and written the new version here.
BORDERS_FOR = "5.1"
BORDERS = ((26.0, 5), (13.5, 4), (7.5, 3), (4.5, 2))
# A model at "max" or "xhigh" against the same model at "high": the median of the 14 and
# 15 models that they measured at both (2026-12-24).
TOO_GOOD = {"max": 0.92, "xhigh": 0.94}

EFFORTS = {
    "max",
    "xhigh",
    "high",
    "medium",
    "low",
    "minimal",
    "non-reasoning",
    "reasoning",
}
# For the effort that we send: the rows to look at, the nearest first. A row at "low"
# or without thinking says too little about a model that we let think.
NEAREST = {
    "high": ("high", "", "reasoning", "xhigh", "max", "medium"),
    "xhigh": ("xhigh", "max", "high", "", "reasoning", "medium"),
    "medium": ("medium", "", "reasoning", "high", "xhigh", "max"),
}


def effort_of(tier) -> str:
    """The effort that we send with this tier; "high" when we leave it to the model."""
    body = getattr(tier, "extra_body", None) or {}
    sent = (body.get("reasoning") or {}).get("effort") or body.get("reasoning_effort")
    sent = (sent or getattr(tier, "thinking", None) or "high").lower()
    return sent if sent in NEAREST else "high"


def _key(name: str) -> str:
    return dotted(re.sub(r"[\s_-]+", "-", name.strip().lower()))


def _split(name: str) -> tuple[str, str]:
    """("glm-5.3-flash", "max") of "GLM-5.3-Flash (Max)"."""
    inside = re.search(r"\(([^()]*)\)\s*$", name)
    if inside is None:
        return _key(name), ""
    effort = _key(inside[1].split(",")[0])
    if effort in EFFORTS:
        return _key(name[: inside.start()]), effort
    # "Qwen3.8 Max (0902)": it belongs to the name
    return _key(re.sub(r"[(),]", " ", name)), ""


@dataclass(slots=True)
class Scores:
    version: str
    # name -> effort -> their score. Never shown: not in a repr either.
    rows: dict[str, dict[str, float]] = field(default_factory=dict, repr=False)

    @property
    def usable(self) -> bool:
        return self.version == BORDERS_FOR

    def strength_of(self, model_id: str, effort: str = "high") -> int | None:
        """Our 1 to 5 for a provider's id, or None: not listed, or not measured."""
        if not self.usable:
            return None
        name = clean(model_id)
        for text in dict.fromkeys((name, without_date(name))):
            efforts = self.rows.get(_key(text))
            if not efforts:
                continue
            for wanted in NEAREST[effort]:
                if wanted in efforts:
                    higher = wanted != effort and wanted in TOO_GOOD
                    return _to_strength(
                        efforts[wanted] * (TOO_GOOD[wanted] if higher else 1.0)
                    )
        return None


def _to_strength(number: float) -> int:
    return next((ours for border, ours in BORDERS if number >= border), 1)


def _add(rows: dict, item: dict) -> None:
    number = (item.get("evaluations") or {}).get(INDEX)
    if not isinstance(number, (int, float)) or isinstance(number, bool):
        return  # null: they have not measured it
    name, effort = _split(str(item["name"]))
    maker = _key(str((item.get("model_creator") or {}).get("name") or ""))
    rows.setdefault(name, {}).setdefault(effort, float(number))
    # "Tencent Hy4" is "hy4" at the providers.
    if maker and name.startswith(f"{maker}-"):
        rows.setdefault(name.removeprefix(f"{maker}-"), {}).setdefault(
            effort, float(number)
        )


def read(get=requests.get) -> tuple[Scores | None, str]:
    """(the scores, "") or (None, why). Never an exception: the job goes on without."""
    key = os.environ.get(KEY, "").strip()
    if not key:
        return None, f"{KEY} is not set"
    scores = Scores("")
    for page in range(1, MOST_PAGES + 1):
        body, why = _page(get, key, page)
        if body is None:
            return None, why
        try:
            version = str(body["intelligence_index_version"])
            if page > 1 and version != scores.version:
                return None, "its index changed while it was read"
            scores.version = version
            for item in body["data"]:
                _add(scores.rows, item)
            more = bool(body["pagination"]["has_more"])
        except (KeyError, TypeError, AttributeError) as exc:
            return None, f"its list has another shape ({exc.__class__.__name__})"
        if not more:
            break
    return (scores, "") if scores.rows else (None, "it holds no score")


def _page(get, key: str, page: int) -> tuple[dict | None, str]:
    why = ""
    for attempt in range(2):  # once more, for a broken connection or a 5xx only
        if attempt:
            time.sleep(1.0)
        try:
            reply = get(
                URL,
                headers={"x-api-key": key},
                params={"page": page},
                timeout=(10, 30),
                allow_redirects=False,  # the key stays with them
            )
        except requests.RequestException as exc:
            why = f"no connection ({exc.__class__.__name__})"
            continue
        if reply.status_code == 200:
            try:
                return reply.json(), ""
            except ValueError:
                return None, "its answer is not JSON"
        why = f"HTTP {reply.status_code}"
        if reply.status_code < 500:
            break
    return None, why
