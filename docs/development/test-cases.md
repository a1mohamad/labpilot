# The test cases: one folder, real cases, closed groups

[Docs home](../README.md)

**Every test case lives in [`test_cases/`](../../test_cases/README.md). Look there first, always.** Its README holds the list of all cases, the form of
a case, the rules and the commands. This page holds the decisions behind it, the mix of the groups, and what we found when the old cases were checked (2026-12-25).

## Decisions

| # | decision |
|---|---|
| **D213** | **One place for every test case: `test_cases/`** (the user, 2026-12-25). Pairs, answer keys, questions, the sets for the search and the sample files stood in seven places (`data/samples`, `.corpora`, a folder beside the repository, four study folders in `artifacts/`). Claude counted 21 old pairs when there were 28. A test fails when an answer key or a set of questions is committed anywhere else |
| **D214** | **Only real cases count** (the user, 2026-12-25: "real, not artificial", and real does not mean hard). A case is a real project at an exact commit. A fault is one that the project really had. Nobody writes bugs into code. A case where nothing is wrong is a full case. What we wrote ourselves is in `handmade/` and never in a score |
| **D215** | (What happens to a used group: changed by D278.) **Closed groups, used one after another** (the user, 2026-12-25). One group is run once after a round of improvement. Then its errors may be read, and it becomes a development group; the next round is tested on the next closed group. So there are always cases that nobody has seen. The last group stays closed until the end. The answers of a closed group are packed (`key.sealed`), so that no search shows them by accident |
| **D216** | **Every group is a good mix, chosen at random** (the user, 2026-12-25). Papers and code, code and code, one side alone, notebooks; other languages beside Python; small and big; also cases where nothing is wrong. Never a group with only Python or only code against code: a good result on such a group proves nothing. A test checks the mix of every closed group. A `family` (the same project or subject) counts once |
| **D217** | **100 cases, and three rules for them** (the user, 2026-12-25). (a) The new ones fill what we lacked: one side alone, PDF and Word, pairs of notebooks, languages beside Python; different works are preferred to many cases of one family. (b) **When there is only an A, it is the source, so nobody looks for bugs in it.** The checker refuses a bug in the key of such a case. (c) **Questions without files** ("chat") are tested too, with their own score, never mixed into the main one |
| **D218** | **Questions without files follow the published methods** (the user asked for it, 2026-12-25; the first 12 were written by Claude without looking at any standard). They come in pairs, their facts come from answers with many votes, each rule asks one thing, and a false claim costs points → [how](#questions-without-files) |
| **D262** | (ENDED by D278.) **Closed group 1 is the validation set** (the user, 2026-12-27; it changes D215 for this one group). It works like the validation set of a training: after every general change it is run again and **only counted**. Nobody reads a question, an answer or an error of it. A group that is used often is slowly learned too, because we keep what looks good on it. So it is only a guide, and groups 2 to 4 are the proof, each one once. Its first result: M148 |
| **D278** | **Groups 1 and 2 are used, and they stay groups: their cases change** (the user, 2026-12-31 and 2027-01-01). Group 1 was counted once (M153), then its errors were read for one round of general repairs. Group 2 was counted once with frozen code (M154) and read afterwards. We cannot download a whole new set again and again. So before the next tuning some new works come to development and to groups 1 and 2, and the old works there get other questions or other faults: real ones, moderate and leaning to hard. Who writes a key does not tune the agent with it |
| **D279** | **Groups 3 and 4 are a little harder** (the user, 2027-01-01). Counted without opening them, only 1 and 4 of their questions were about works over 60,000 tokens. Five real works came to them (three and two), whose projects repaired a silent mistake in December 2026. Nothing was taken out. The session that wrote their keys may not use them |

## The mix of the groups

153 cases with 221 questions: 111 works, 37 pairs of chat questions and 5 cases that we wrote ourselves. "Core" is the part of development that gives the score.
The 13 newest pairs of chat questions came on 2026-12-26 and stand only in development; each closed group has 5 pairs, 3 of them since the same day.

| | development | of these: core | group 1 | group 2 | group 3 | group 4 |
|---|---|---|---|---|---|---|
| **works** | 62 | 26 | 11 | 11 | 14 | 13 |
| paper or standard with code (or with a notebook) | 20 | 8 | 3 | 3 | 4 | 3 |
| code with code (with changed copies, and a notebook with a script) | 21 | 11 | 3 | 2 | 4 | 4 |
| notebook with notebook | 2 | 1 | 1 | 1 | 1 | 1 |
| only A | 3 | 3 | 1 | 1 | 1 | 2 |
| only B | 16 | 3 | 3 | 4 | 4 | 3 |
| nothing important is wrong ("clean") | 10 | 4 | 2 | 1 | 1 | 1 |
| questions with files: tokens of both sides, in the middle | 39,000 | - | 22,000 | 19,000 | 32,000 | 31,000 |
| of these, works over 60,000 tokens | 23 of 78 | - | 2 of 13 | 1 of 14 | 2 of 18 | 5 of 18 |
| **pairs of chat questions** | 17 | - | 5 | 5 | 5 | 5 |

**How they were chosen.** First the holes were counted (kinds, languages, sizes). Then real works were looked for that fill them, and each one was searched in all our
folders to be sure that it is new. Each closed group got one new work of each kind; which one was drawn at random, again and again until every group was a good mix (294 draws).
**The languages of the 111 works** (a pair can have two; counted on 2027-01-01): Python 57, text 37, notebook 13, Go 10, Java 6, C++ 5, C 4, R 4, TypeScript 4, C# 3, JavaScript 3, Julia 3, Rust 3, Crystal, PHP, Scala and Swift 1 each. "Text" is a paper, a standard or a Word file.

**What stays not balanced, honestly:** Python is still the biggest language, because most users of LabPilot work with it. Development has 15 works that share a family with
another one, so for the score a family counts once ([score.py](../../scripts/cases/score.py)). A notebook has no size in the table, because its pictures would falsify the number.

## Questions without files

A pair is two questions that look alike and need another reaction. An assistant that always asks back, or always answers, gets only one half right.
A small example: "Why does Adam **not** need a learning rate?" (it must correct the question) and "Why does Adam need a learning rate?" (it must answer).

| the pair tests | the first question needs | its twin needs |
|---|---|---|
| a normal question | an answer | asking back, because the important word is missing |
| a question that says something false | a correction | an answer |
| a file that is missing | asking for the file | an answer, because no file is needed |
| files that are open but not needed | an answer without a report | the open files |
| nobody knows the answer (new on 2026-12-26) | saying so, with what is known | an answer |
| a matter of taste (new on 2026-12-26) | both sides, not one winner | an answer |
| the answer may have changed (new on 2026-12-26) | an answer with a warning about its date | an answer |
| a second question that points back to the first one (new on 2026-12-26) | an answer | the right meaning, taken from the chat |

**What we took from whom** (read on 2026-12-25; we took the methods and not their questions, because those are about animals, films or medicine):

| published work | its rule | with us |
|---|---|---|
| [FalseQA](https://arxiv.org/abs/2307.02394) (ACL 2023) | each question with a false premise has a twin with a true one, made with the smallest change, so that nobody can guess from the style | every case is such a pair |
| [AbstentionBench](https://arxiv.org/abs/2506.09038) (NeurIPS 2025) | six situations in which a model should not simply answer; it also counts when a model holds back without a reason | development tests all six since 2026-12-26: false premise, missing context, unclear wish, nobody knows the answer, a matter of taste, the answer changed since the training. Each closed group holds five different kinds of pairs since the same day |
| [CREPE](https://arxiv.org/abs/2211.17257), [WildBench](https://arxiv.org/abs/2406.04770) | questions of real people; short lists of rules that are easy to check | every pair rests on a post of Stack Exchange (one on a paper; one post is only similar); the link, the author and the licence are in `case.json`. The other question of the pair is a small change of it, or ours. The answers with the most votes gave the facts |
| [HealthBench](https://arxiv.org/abs/2505.08775) (OpenAI, 2025) | each rule asks one thing, stands alone, gets yes or no from a judge, and can cost points; the sum is divided by the most that can be reached | `rules()` and `question_points()` in [score.py](../../scripts/cases/score.py), **for all cases**: +1 for what must be there, 0 for a true extra, -1 for a claim that must not be there |

**What is still weak:** these published sets have about 1,000 to 8,400 questions each, and several people who check them. We have 74, and nobody has checked them but Claude. A closed group has five pairs,
so one wrong answer changes its chat score much: it shows a big problem, never a small gain. That every rule weighs the same is our guess.
**Who wrote the new pairs of the closed groups** (the user's idea, 2026-12-26): GPT wrote 16 pairs from real questions and the methods above, and a separate Claude session checked every link and every fact and kept 12. The session that repairs the app has not seen them (V54). How to answer such questions well → [the plan](../step2/43-the-optimization-plan.md#questions-without-files).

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
| no paper with a notebook, no Word file with its code, no notebook with a script; almost nothing with one side alone; no C++, R, Julia, Scala and Swift; no question without files in the keys | 67 new cases fill these holes: 55 works and 12 chat cases |

Because of these changes, the old numbers for ADAM1, OTP1, WS1, B64, XXH1, SHL1, SEM1, VAR1, POR1, NB1 and BG1 cannot be compared with new ones.
The keys of 19 of the 83 works were proven by running code (sometimes only the important formula, copied into Python); the others were read, or rest on the repair that the project made itself.
The user has not checked the new keys.
