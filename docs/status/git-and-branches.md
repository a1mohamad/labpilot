# Git state and branches

[Docs home](../README.md)

### Git state and branches

**2026-12-25.** `main` holds the redesign and the revision of the docs since `c99efb4` (pull request 5, from `refactor/redesign`, which was made from
`b029f86`). The user allowed Claude to merge one docs pull request, the plan of the new page ([the plan](../step3/frontend-and-login.md)).

**The rules**

- Only the user commits to `main` or merges into it. A new branch needs the user's permission, every time.
  **One exception** (the user, 2026-12-25), only for the issue about accuracy and speed: Claude may merge its small pull requests ("Part of") when the tests pass, a review is done and a gain was measured. The last one ("Closes") is merged by the user.
- Until November finished work went to `main` one file at a time, as new commits. So an old branch looks "ahead of main" although `main` has the same content.
  Since December work reaches `main` by a pull request.

**Branches**

| branch | state |
|---|---|
| `refactor/redesign` | merged by pull request 5 |
| `feat/optimize-redesign` | made from `4861ae8` on 2026-12-25. Its first part (the test cases and the plan, no product code) is on `main` since 2026-12-25 (pull requests [8](https://github.com/a1mohamad/labpilot/pull/8) and [10](https://github.com/a1mohamad/labpilot/pull/10)); the work on accuracy and speed goes on here |
| `docs/step3-frontend-plan` | the plan of the new page and the login, docs only |
| `feat/auto-models`, `feat/model-updates`, `feat/model-updates-2` | merged by pull requests |
| `auto/model-update` (only on GitHub) | belongs to the weekly job ([the chain update](../step3/daily-chain-update.md)) |
| `feat/big-repos` | slice 12 before the redesign. Its summary part is on `main` |
| `feat/routing`, `feat/stored-summaries`, `feat/extract-outcomes`, `feat/find-differences`, `feat/correspondence-gate`, `feat/check-claims`, `feat/claims-check`, `feat/follow-ups`, `feat/plan-to-run`, `feat/planner`, `feat/parallel-nodes`, `refactor/split-services` | slices 3 to 11, finished, kept |
| `feat/agent-nodes` | slice 2, kept. Its commit `63a0381` (better citations are owed at the end of Step 2) never reached `main`; the point itself stands on [current status](current.md#open-now) |
| `feat/reranking`, `feat/selector`, `feat/jev-probe` | **dead, never continue there**: the first holds an older test file with key names in it, the second is an older form of work that is on `main`, the third is the same as `main` was |

Older branches of Steps 0 and 1 are finished too. Which branch held which slice, with the hashes →
[the archive](../archive/status/git-and-branches.md).
