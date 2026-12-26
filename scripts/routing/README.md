# scripts/routing - keep the models and the routes up to date

The routes of `labpilot/llm/routes.py` are computed. Three files feed them:

| file | what it says | who writes it |
|---|---|---|
| `labpilot/llm/registry/state.py` | which models are dead or not trusted, one line each | the weekly job, or you by hand |
| `labpilot/llm/ratings.py` | one row per model: strength, seconds, calls a day | `write_ratings.py` |
| `labpilot/llm/accuracy.py` | how well each model did each task | you, with the rows of `bench_tasks.py report` |

Run every script from the repository root, with the virtual environment active. They
write only under `artifacts/routing-bench/` (git-ignored), except with `--apply`, and
except `speed_check.py`, which adds its sitting to `model_history.json` (`--no-save`
stops that).

## The weekly job

`.github/workflows/model-update.yaml` runs it every Saturday and opens ONE pull
request. The rules and the reasons: `docs/step3/daily-chain-update.md` (D185, D187).

```
python -m scripts.routing.weekly                 # a dry run on your own machine
python -m scripts.routing.publish --dry-run      # what it would do on GitHub
```

The dry run spends quota (about 150 calls), takes 5 to 25 minutes and never more than
50. Read `artifacts/routing-bench/weekly/pull_request.md`. A second run on the
same day does not repeat a call.

**New models are added by the job** (D195): 5 real calls, 4 good ones. One model is one
line of `labpilot/llm/registry/added_models.jsonl`.

- You do not want one: delete its line in the pull request, then merge. It never comes back.
- You want it again: delete its line in `scripts/routing/refused_models.txt`.
- Its strength is wrong: change the number in its line. The job leaves your number alone.

| script | what it does | quota |
|---|---|---|
| `weekly.py` | the steps in order and the new files | about 150 calls |
| `report.py` | the text of the pull request; it cleans the texts of the providers | none |
| `job_files.py`, `refused.py` | the 7 data files, and what a person deleted from them | none |
| `new_models.py` | which new models are tested and added (no network) | none |
| `strength.py` | how strong a new model is, 1 to 5, by four rules (D196) | none |
| `scores.py` | asks Artificial Analysis; no score ever leaves this file | 5 of 100 requests a day |
| `decision_check.py` | do the decision models work, are there new ones? (D197) | 3 a model |
| `publish.py` | the branch `auto/model-update` and its pull request | none |
| `decisions.py` | which of OUR models to call, and what follows (no network) | none |
| `free_lists.py` | the lists of all 13 providers: GONE, BACK, NEW, UNKNOWN | none |
| `calls.py` | one test call with a hard end; a stop for each provider and the job | |
| `names.py` | which model is this id? The family and strength of each model | none |
| `history.py` | the last 3 sittings in `model_history.json`: trust and speed | none |
| `daily_limits.py` | the calls a day of a model, where the list of its provider states them (LiteRouter) | none |
| `speed_check.py` | the same calls by hand, for the models you name | 1 or 5 a model |
| `write_ratings.py` | proposes `ratings.py` | none |
| `compare_routes.py` | how the first models of each task would change | none |

## By hand

Test some models, and see what it does to the routes:

```
python -m scripts.routing.speed_check --only "Kimi K3.2" "Hy4 Flash" --dead
python -m scripts.routing.write_ratings
python -m scripts.routing.compare_routes
python -m scripts.routing.write_ratings --apply
python -m pytest tests/unit/llm tests/unit/routing -q
```

**Add a new model by hand** (the job does it on Saturday without you): (1) a tier in `labpilot/llm/registry/<gateway>.py`, with the limits
from its provider's page; (2) its place in `order.py` and its name in `__init__.py`;
(3) a line in `FAMILY` and one in `IDS` of `names.py`; (4) a line in `DEAD` of
`state.py` ("new, not tested yet"); (5) `weekly --apply`, or wait for Saturday: after 4
good calls of 5 it is trusted (D189).

**A model is dead, or it is back:** move its line in `state.py`. Nothing else.

**No call can block you.** The limits are at the top of `calls.py`: 20 s (strong Gemini 25) for the first
piece, 60 s for a short call, 120 s for a long one, no limit for one
provider, 50 minutes for the whole job. One retry, only for a broken connection or a 5xx. Three
failures in a row stop a provider, and its other models are UNKNOWN, never dead.

## When a model, a prompt or a task changes (accuracy)

`bench_tasks.py` asks each model DIRECTLY and ALONE (no route, no fallback), with the same
real prompts, and scores the answers with the points of the key. Not part of the weekly job
yet (slice 13).

```
python -m scripts.routing.bench_tasks run <cases> "<tier name>" "<tier name>"
python -m scripts.routing.bench_tasks report <cases>     # the rows for accuracy.py
python -m scripts.routing.compare_routes
```

`<cases>` is a folder with one JSON file for each task; the format is at the top of the
script. The cases of 2026-12-25 are in `artifacts/redesign/bench/tasks` (made by
`make_tasks.py` there, from saved prompts). Every answer is saved, so a run can be stopped,
and a corrected pattern of a key scores the saved answers again without a new call.

The old bench (`collect_data.py`, `bench.py`, `analyze_bench.py`) measured the tasks of the
planner and left with them (2026-12-25); it is in the git history.

Rules that keep the numbers honest:

- every script that calls a model checks the network first (the exit ISP and a
  Google probe);
- a call refused for quota counts neither as right nor as wrong;
- read what a prompt really asks before you score it: one model got 0 because it obeyed
  ("only behaviour") and the key asked for values;
- a score rests on few cases: a result on 1 or 2 cases is pulled toward the
  guess from the model's strength in `routes.accuracy`;
- the answer keys were written before any model was scored. Never change a key
  after reading a result; add new cases instead;
- review the first 3 models of each task (`compare_routes.py`) before `--apply`.
