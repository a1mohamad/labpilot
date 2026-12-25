# The test cases: one folder, real cases, closed groups

[Docs home](../README.md)

**Every test case lives in [`test_cases/`](../../test_cases/README.md). Look there first, always.** Its README holds the list of all cases, the form of
a case, the rules and the commands. This page holds the decisions behind it, the mix of the groups, and what we found when the old cases were checked (2026-12-25).

## Decisions

| # | decision |
|---|---|
| **D213** | **One place for every test case: `test_cases/`** (the user, 2026-12-25). Pairs, answer keys, questions, the sets for the search and the sample files stood in seven places (`data/samples`, `.corpora`, a folder beside the repository, four study folders in `artifacts/`). Claude counted 21 old pairs when there were 28. A test fails when an answer key or a set of questions is committed anywhere else |
| **D214** | **Only real cases count** (the user, 2026-12-25: "real, not artificial", and real does not mean hard). A case is a real project at an exact commit. A fault is one that the project really had. Nobody writes bugs into code. A case where nothing is wrong is a full case. What we wrote ourselves is in `handmade/` and never in a score |
| **D215** | **Closed groups, used one after another** (the user, 2026-12-25). One group is run once after a round of improvement. Then its errors may be read, and it becomes a development group; the next round is tested on the next closed group. So there are always cases that nobody has seen. The last group stays closed until the end. The answers of a closed group are packed (`key.sealed`), so that no search shows them by accident |
| **D216** | **Every group is a good mix, chosen at random** (the user, 2026-12-25). Papers and code, code and code, one side alone, notebooks; other languages beside Python; small and big; also cases where nothing is wrong. Never a group with only Python or only code against code: a good result on such a group proves nothing. A test checks the mix of every closed group. A `family` (the same project or subject) counts once |
| **D217** | **100 cases, and three rules for them** (the user, 2026-12-25). (a) The new ones fill what we lacked: one side alone, PDF and Word, pairs of notebooks, languages beside Python; different works are preferred to many cases of one family. (b) **When there is only an A, it is the source, so nobody looks for bugs in it.** The checker refuses a bug in the key of such a case. (c) **Questions without files** ("chat") are tested too, with four kinds: a normal question, a question that says something false, a missing file, and files that are open but not needed. They have their own score, never mixed into the main one |

## The mix of the groups

100 cases with 131 questions: 83 works, 12 chat questions and 5 cases that we wrote ourselves. "Core" is the part of development that gives the score.

| | development | of these: core | group 1 | group 2 | group 3 | group 4 |
|---|---|---|---|---|---|---|
| **works** | 39 | 26 | 11 | 11 | 11 | 11 |
| paper or standard with code | 11 | 8 | 3 | 3 | 3 | 3 |
| code with code (with changed copies, and a notebook with a script) | 20 | 11 | 3 | 2 | 4 | 3 |
| notebook with notebook | 2 | 1 | 1 | 1 | 1 | 1 |
| only A | 3 | 3 | 1 | 1 | 1 | 2 |
| only B | 3 | 3 | 3 | 4 | 2 | 2 |
| nothing important is wrong ("clean") | 6 | 4 | 2 | 1 | 1 | 1 |
| small (under about 10,000 tokens of code) / middle / big (50,000 or more) | 13 / 12 / 10 | 11 / 8 / 4 | 3 / 4 / 1 | 4 / 5 / 0 | 3 / 6 / 1 | 5 / 1 / 3 |
| **chat questions** | 4 | - | 2 | 2 | 2 | 2 |

**How they were chosen.** First the holes were counted (kinds, languages, sizes). Then real works were looked for that fill them, and each one was searched in all our
folders to be sure that it is new. Each closed group got one new work of each kind; which one was drawn at random, again and again until every group was a good mix (294 draws).
**The languages of the 83 works** (a pair can have two): Python 40, text 27, notebook 12, Go 8, Java 5, C 4, C++ 4, TypeScript 4, Rust 3, Julia 2, JavaScript 2, C# 2, Scala 1, Swift 1, R 1, PHP 1. "Text" is a paper, a standard or a Word file.

**What stays not balanced, honestly:** Python is still the biggest language, because most users of LabPilot work with it. Development has 15 works that share a family with
another one, so for the score a family counts once ([score.py](../../scripts/cases/score.py)). A notebook has no size in the table, because its pictures would falsify the number.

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
| no paper with a notebook, no Word file with its code, no notebook with a script; almost nothing with one side alone; no C++, R, Julia, Scala and Swift; no question without files in the keys | 67 new cases fill these holes: 55 works and 12 chat questions |

Because of these changes, the old numbers for ADAM1, OTP1, WS1, B64, XXH1, SHL1, SEM1, VAR1, POR1, NB1 and BG1 cannot be compared with new ones.
The keys of 19 of the 83 works were proven by running code (sometimes only the important formula, copied into Python); the others were read, or rest on the repair that the project made itself.
The user has not checked the new keys.
