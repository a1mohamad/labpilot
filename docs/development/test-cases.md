# The test cases: one folder, real cases, closed groups

[Docs home](../README.md)

**Every test case lives in [`test_cases/`](../../test_cases/README.md). Look there first, always.** Its README holds the list of all cases, the form of
a case, the rules and the commands. This page holds the decisions behind it and what we found when the old cases were checked (2026-12-25).

## Decisions

| # | decision |
|---|---|
| **D213** | **One place for every test case: `test_cases/`** (the user, 2026-12-25). Pairs, answer keys, questions, the sets for the search and the sample files stood in seven places (`data/samples`, `.corpora`, a folder beside the repository, four study folders in `artifacts/`). Claude counted 21 old pairs when there were 28. A test fails when an answer key or a set of questions is committed anywhere else |
| **D214** | **Only real cases count** (the user, 2026-12-25: "real, not artificial", and real does not mean hard). A case is a real project at an exact commit. A fault is one that the project really had. Nobody writes bugs into code. A case where nothing is wrong is a full case. What we wrote ourselves is in `handmade/` and never in a score |
| **D215** | **Closed groups, used one after another** (the user, 2026-12-25). One group is run once after a round of improvement. Then its errors may be read, and it becomes a development group; the next round is tested on the next closed group. So there are always cases that nobody has seen. The last group stays closed until the end. The answers of a closed group are packed (`key.sealed`), so that no search shows them by accident |
| **D216** | **Every group is a good mix, chosen at random** (the user, 2026-12-25). Papers and code, code and code, one side alone, notebooks; other languages beside Python; small and big; also cases where nothing is wrong. Never a group with only Python or only code against code: a good result on such a group proves nothing. A test checks the mix of every closed group. A `family` (the same project or subject) counts once |

## Why closed groups

A change that is made after reading the errors of a case fits that case. This is overfitting, as in machine learning, and the old product had this problem:
the redesign gained five causes on the questions we had worked with, and nothing on the ones we had not ([42](../step2/42-the-redesign-measured.md#the-held-out-pairs-one-time)).
So we look for the real cause of an error, name its KIND in general words, and repair the kind. If the development cases get better and the closed group does not,
the change is taken out. This is a warning, not a reason to be timid: new and bold ideas are welcome when they are tested this way.

## What was wrong with the old cases

| what we found | what we did |
|---|---|
| nine cases (ADAM1, OTP1, WS1 and six of slice 9) had bugs that Claude had written into real code, four in one file | the true files are back, and each one has the same fingerprint as the original on GitHub. The planted changes are kept as small patches in `handmade/planted/`. Three of these cases now have nothing important that is wrong, which we needed too |
| the key of NB1 said that a typo (`trianable`) freezes the network. The source of Keras 3 shows that it does not | it is a trap now: whoever calls it a cause is wrong |
| the question of BG1 named two accuracies that were invented, and B's recipe is the stronger one | a neutral question |
| the paper of S3 (quora) is invented, and C3 to C6 were written by us | in `handmade/`, not in a score |
| Adam and LoRA were given as text files | the real PDFs, as a user would send them |
| M1 was a part of F1; S1, PPO1 and SAC1 are parts of F1, and S2 of P2 | M1 is gone, the others are marked as one family |
| no paper with a notebook, no Word file with its code, no notebook with a script; no C++ and no R | 30 new cases fill these holes: 6 in development, 24 in four closed groups |

Because of these changes, the old numbers for ADAM1, OTP1, WS1, B64, XXH1, SHL1, SEM1, VAR1, POR1, NB1 and BG1 cannot be compared with new ones.
There are 63 cases with 77 questions. The keys of 10 of the 58 real cases were proven by running code; the others were read, or rest on the repair that the project made itself.
The user has not checked the new keys.
