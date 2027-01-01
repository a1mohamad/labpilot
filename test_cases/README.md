# test_cases: the one place for everything we test with

**Every test case of LabPilot lives here, and nowhere else.** No pair, no answer key, no list of questions and no
sample file may stand in `artifacts/`, `data/`, a folder beside the repository or a scratch folder. Before 2026-12-25
they stood in seven places, and some were forgotten. A test (`tests/unit/test_cases_folder.py`) fails when that happens again.

| folder | what is in it | used for |
|---|---|---|
| `questions/development/` | cases that may be read and used while we work | finding out what is wrong, and measuring a change |
| `questions/closed/group_1` to `group_4` | 16 to 19 cases each that nobody has run before their turn. The answers are packed (`key.sealed`) | one group, once, after a round of improvement |
| `questions/handmade/` | small cases that we wrote ourselves, and `planted/`: the bugs that were once put into real code | a quick check, **never in a score** |
| `questions/old_keys/` | the keys as they were first written: how they were made and scored | history |
| `questions/user_wordings.md` | 240 ways to ask, in the words of users, for 14 of the cases and for a chat | questions in the words of users |
| `search/<name>/queries.json` | 23 sets of questions with the lines that answer them | measuring the search and the reranker |
| `files/` | PDF and Word files | the tests of the file readers |

Only on this computer, because it is the work of other people (git ignores it): the `A/` and `B/` of the cases,
`search/texts/` (the projects that the search sets ask about), `files/papers_big/` (18 papers without code) and `sources/` (clones of projects).

## One case

```
RG1_two_rouge_libraries/
  A/          the reference (not there when the case is "only B")
  B/          the work of the user (not there when it is "only A")
  case.json   what it is, where each side comes from (project, commit, licence), and the questions
  key.json    the answers: the items with the real line of code, and what a good answer must name
```

An item has a `kind`: `difference`, `bug`, `fact`, `concept` (the idea is wrong), or `trap` (it looks wrong and is right).
An answer has `main` (must be named), `also` (true, may be named), `say` (a sentence that must be in the answer) and `never` (what an
honest answer must not claim). `checked` says if we ran both sides or only read them.

**An answer key is for scoring. It may never reach a prompt, a document, or the text of a tool.**

**A chat case** has no `A/` and no `B/` (`kind` is `chat`). It is a **pair**: a question and a twin that looks alike and needs another reaction.
`right` names the reaction: `answer`, `correct the question`, `ask`, `use the files`, `say that it is not known`, `give both sides` or
`say that it may have changed`. A question with `after` is the second one of the same chat. `source` says where the question comes from (a link, its author
and licence, or "a small change of the other question"). `asks` says what the pair tests. `beside` names the case whose files are open while both are asked;
that case is always in the same group. Why pairs → [the test cases](../docs/development/test-cases.md#questions-without-files).

**Every rule of an answer (`say`, `never`, and the `what` of an item) asks one thing and can be judged alone** with yes or no: "says that Adam needs a learning rate",
never only "yes". Write "for example" when several answers are good. `scripts/cases/score.py` makes the list for a judge (`rules`) and the points: +1 for `main` and `say`,
0 for `also`, -1 for `never`.

## The rules

1. **Real, not made up.** Real projects, at an exact commit. A fault is one that the project really had: it was repaired later, or we found it and proved it.
   We do not write bugs into code. On 2026-12-25 every file was compared with the original on GitHub, and nine old cases got their true files back.
2. **Real does not mean hard.** Some cases are easy, and in some nothing is wrong. "I found no real bug" is then the right answer.
3. **A good mix, at random.** Each group has papers with code, code with code, and one side alone; other languages beside Python; small and big ones.
   Never a group with only Python or only code against code. `python -m scripts.cases.check` shows the mix.
   The closed groups were drawn at random (seeds 20261225 and 20261226) until each one was a good mix.
4. **Closed group 1 is only counted** since 2026-12-27: it is run after every general change, and nobody reads its answers or errors (D262).
   **Every other closed group is opened once.** Run it after a round of improvement, count, and only then read its errors. From that moment it is a
   development group: move its folder to `development/`. The last group stays closed until the very end.
5. **Development gets better and the closed group does not: that is overfitting.** Say it, and take the change out.
6. **One project counts once.** Cases with the same `family` share their code or their subject. `scripts/cases/score.py` first takes the mean
   inside a family, then over the families. The cases marked "core" are a good mix with few repeats; use them for the score, and the others
   when you need more of one kind.
7. A question may say something that is not true ("why is mine worse?"). Then `say` or `never` holds what an honest answer must correct.
8. **A alone is the source.** When there is only an A, the user wants to understand it, so nobody looks for bugs in it. A bug list there is a wrong answer.
9. **Chat questions have their own score.** They are easy for a strong model, and mixed into the main score they would hide a bad comparison.

## What is still thin

Each closed group has only one pair of notebooks. R, PHP, Swift and Scala stand in one case each, and there are only two Word files. Most cases
have one or two questions, and almost no case has a longer chat with follow-up questions. Rust, Go, Java, Julia, Swift, Scala, C, C++ and R were
not run on this computer: those keys were read, checked with a copy of the formula in Python, or rest on the repair of the project. The models may
know the famous works from their training (Raft, MapReduce, the Titanic notebooks); the faults that were repaired in November and December 2026 are
the best test against that.

## Commands

```bash
python -m scripts.cases.check            # is every case sound? every quoted line must stand in its file
python -m scripts.cases.check --readme   # write the list below again
python -m scripts.cases.fetch            # download the A and B that are missing on this computer
python -m scripts.cases.undo_repairs     # build the changed copies from the history of their projects
```

`fetch` needs an address. It cannot get the notebooks of the user (NB1, NB2) and eight texts that were cut or changed a little, so that only the important sections stand in them
(A of B64, OTP1, PUN1, SEM1, VAR1, WS1 and XXH1, and B of VAR1): these are only on the user's computer, and their `source` says where they come from. Keep a backup of them.

A new case: make the folder with both json files, run `fetch`, then `check --readme`. The licences of the search sets and the sample files are in [SOURCES.md](SOURCES.md).

## The list

<!-- list: start -->
| group | case | what it is | kind | languages | questions |
|---|---|---|---|---|---|
| closed/group_1 | CH11 | Two chat questions | chat | - | 2 |
| closed/group_1 | CH36 | Two chat questions | chat | - | 2 |
| closed/group_1 | CH43 | Two chat questions | chat | - | 2 |
| closed/group_1 | CH45 | Two chat questions | chat | - | 2 |
| closed/group_1 | CH7 | Two chat questions | chat | - | 2 |
| closed/group_1 | CL2 | A library that tries things again | only B | Python | 1 |
| closed/group_1 | JW1 | Two libraries that compare words, both in Rust | code and code | Rust | 1 |
| closed/group_1 | KMN1 | Two k-means libraries, Python and Julia | code and code | Python and Julia | 2 |
| closed/group_1 | MR1 | The MapReduce paper | only A | text | 1 |
| closed/group_1 | NB3 | A notebook that compares ways to train | only B | notebook | 1 |
| closed/group_1 | PN1 | A paper on unknown images and its notebook | paper and notebook | text and notebook | 1 |
| closed/group_1 | REG1 | A line fit that is kept up to date, in Java | only B | Java | 2 |
| closed/group_1 | SIP1 | The SipHash paper and its C code | paper and code | text and C | 1 |
| closed/group_1 | SP1 | A paper on attacks on image models and its code | paper and code | text and Python | 1 |
| closed/group_1 | TS1 | Two programs that draw data as a map (t-SNE) | code and code | C++ and Python | 1 |
| closed/group_1 | TTN1 | Two notebooks about the Titanic | notebook and notebook | notebook | 1 |
| closed/group_2 | BMS1 | A notebook about translation | only B | notebook | 2 |
| closed/group_2 | CH10 | Two chat questions | chat | - | 2 |
| closed/group_2 | CH12 | Two chat questions | chat | - | 2 |
| closed/group_2 | CH41 | Two chat questions | chat | - | 2 |
| closed/group_2 | CH42 | Two chat questions | chat | - | 2 |
| closed/group_2 | CH44 | Two chat questions | chat | - | 2 |
| closed/group_2 | CL1 | Two teaching versions of a tokenizer | code and code | Python | 1 |
| closed/group_2 | DA1 | A forecast with sine waves | only B | Python | 1 |
| closed/group_2 | EL1 | A paper on a language model and its code | paper and code | text and Python | 1 |
| closed/group_2 | HNS1 | The HNSW paper and its C++ library | paper and code | text and C++ | 2 |
| closed/group_2 | IMD1 | Two notebooks about film reviews | notebook and notebook | notebook | 1 |
| closed/group_2 | LRU1 | Three caches in one Go library | only A | Go | 1 |
| closed/group_2 | OP1 | A rule that lowers the learning rate | only B | Python | 1 |
| closed/group_2 | RTL1 | Two rate limiters, Java and Go | code and code | Java and Go | 2 |
| closed/group_2 | TD1 | A paper on percentiles and its Java code | paper and code | text and Java | 1 |
| closed/group_2 | TY1 | Normalization of measured curves in TypeScript | only B | TypeScript | 1 |
| closed/group_3 | BBI1 | A paper on planning with a doubtful model, and its code | paper and code | text and Python | 1 |
| closed/group_3 | CE1 | A library that turns categories into numbers: a copy in which old faults are back | changed copy | Python | 1 |
| closed/group_3 | CFR1 | Two notebooks about small pictures | notebook and notebook | notebook | 2 |
| closed/group_3 | CH37 | Two chat questions | chat | - | 2 |
| closed/group_3 | CH39 | Two chat questions | chat | - | 2 |
| closed/group_3 | CH40 | Two chat questions | chat | - | 2 |
| closed/group_3 | CH5 | Two chat questions | chat | - | 2 |
| closed/group_3 | CH9 | Two chat questions | chat | - | 2 |
| closed/group_3 | CJ1 | A reader for settings files in C | only B | C | 1 |
| closed/group_3 | DM1 | One library in two languages | code and code | JavaScript and Python | 1 |
| closed/group_3 | DSU1 | A Python library of helpers for data science | only B | Python | 1 |
| closed/group_3 | DX1 | A Word document with the method, and its code | paper and code | text and Python | 1 |
| closed/group_3 | FSK1 | A small counter for a cache, in Java | only A | Java | 1 |
| closed/group_3 | ISO1 | The Isolation Forest paper and a Spark library | paper and code | text and Scala | 2 |
| closed/group_3 | KP1 | A paper on time series and its code | paper and code | text and Python | 1 |
| closed/group_3 | MED1 | An R package for the analysis of indirect effects | only B | R | 1 |
| closed/group_3 | NS1 | A digit classifier: notebook and script | notebook and code | notebook and Python | 1 |
| closed/group_3 | PCT1 | A statistics library in Go | only B | Go | 2 |
| closed/group_3 | ULD1 | Two libraries for sortable ids, Go and C# | code and code | Go and C# | 2 |
| closed/group_4 | BM1 | Two search libraries with the BM25 formula | code and code | Python | 1 |
| closed/group_4 | CH34 | Two chat questions | chat | - | 2 |
| closed/group_4 | CH35 | Two chat questions | chat | - | 2 |
| closed/group_4 | CH38 | Two chat questions | chat | - | 2 |
| closed/group_4 | CH6 | Two chat questions | chat | - | 2 |
| closed/group_4 | CH8 | Two chat questions | chat | - | 2 |
| closed/group_4 | CR1 | Two readers of cron times | code and code | Python and TypeScript | 1 |
| closed/group_4 | EDG1 | An estimate of trading costs: Python and its C++ version | code and code | Python and C++ | 1 |
| closed/group_4 | ENG1 | Two notebooks that forecast energy use | notebook and notebook | notebook | 2 |
| closed/group_4 | FRD1 | An article about payment fraud, in Word | only A | text | 1 |
| closed/group_4 | HEAP1 | A priority queue in Swift | only B | Swift | 2 |
| closed/group_4 | HL1 | A paper on counting and its C++ code | paper and code | text and C++ | 2 |
| closed/group_4 | MDN1 | Two Markdown parsers, TypeScript and Python | code and code | TypeScript and Python | 2 |
| closed/group_4 | QEC1 | Python code that simulates the repair of errors | only B | Python | 1 |
| closed/group_4 | RF1 | The standard for unique ids | only A | text | 1 |
| closed/group_4 | RFT1 | The Raft paper and a server in Go | paper and code | text and Go | 2 |
| closed/group_4 | VD1 | A paper on the value of training data and its code | paper and code | text and Python | 1 |
| closed/group_4 | YR1 | Scores for probabilities in R | only B | R | 1 |
| development (core) | ADAM1 | The Adam paper and PyTorch's Adam | paper and code | text and Python | 2 |
| development (core) | B64 | Base64 and base32: a standard and a TypeScript library | standard and code | text and TypeScript | 1 |
| development | BG1 | Two recipes to train ResNet-50 | code and code | Python | 1 |
| development | BPB1 | A benchmark for blood pressure and its code | paper and code | text and Python | 1 |
| development (core) | C1 | One good file of a library | only B | Python | 1 |
| development (core) | C2 | The same file twice | code and code | Python | 1 |
| development | CH1 | Two chat questions | chat | - | 2 |
| development | CH21 | Two chat questions | chat | - | 2 |
| development | CH22 | Two chat questions | chat | - | 2 |
| development | CH23 | Two chat questions | chat | - | 2 |
| development | CH24 | Two chat questions | chat | - | 2 |
| development | CH25 | Two chat questions | chat | - | 2 |
| development | CH26 | Two chat questions | chat | - | 2 |
| development | CH27 | Two chat questions | chat | - | 2 |
| development | CH28 | Two chat questions | chat | - | 2 |
| development | CH29 | Two chat questions | chat | - | 2 |
| development | CH2 | Two chat questions | chat | - | 2 |
| development | CH30 | Two chat questions | chat | - | 2 |
| development | CH31 | Two chat questions | chat | - | 2 |
| development | CH32 | Two chat questions | chat | - | 2 |
| development | CH33 | Two chat questions | chat | - | 2 |
| development | CH3 | Two chat questions | chat | - | 2 |
| development | CH4 | Two chat questions | chat | - | 2 |
| development (core) | CI1 | Two projects that train ResNets on CIFAR-10 | code and code | Python | 1 |
| development (core) | CYC1 | A notebook about energy use of buildings | only A | notebook | 1 |
| development | DLB1 | A paper on models that negotiate, and its code | paper and code | text and Python | 1 |
| development | DRP1 | PPO before and after a rewrite | code and code | Python | 1 |
| development | F1 | Reinforcement learning: a library and 33 scripts | code and code | Python | 2 |
| development (core) | FLX1 | The loss functions of a Julia library | only B | Julia | 2 |
| development | GDP1 | A small neural network library in Go | only B | Go | 1 |
| development | GDP2 | A small neural network library in Go, repaired | only B | Go | 1 |
| development | JSM1 | A paper on a sampler and its Julia code | paper and code | text and Julia | 1 |
| development | KOP1 | A paper on forecasts and its code | paper and code | text and Python | 1 |
| development | LBL1 | A program that gives labels to issues | only B | C# | 1 |
| development | LNM1 | Models for data of people over time | only B | Python | 1 |
| development (core) | MB1 | A paper on learning with a model of the world, and its code | paper and code | text and Python | 1 |
| development | MCP1 | Integrals by random points | only B | Python | 1 |
| development | MCP2 | Integrals by random points, repaired | only B | Python | 1 |
| development (core) | MG1 | A tiny library that computes gradients | only A | Python | 2 |
| development (core) | MGT1 | The MaskGIT paper and a PyTorch version | paper and code | text and Python | 2 |
| development (core) | MLP1 | The scores of a C++ machine learning library | only B | C++ | 2 |
| development | MOR1 | Training code of a language model | only B | Python | 1 |
| development | MTA1 | A web app that joins the results of many studies | only B | JavaScript | 1 |
| development | NB1 | Lung X-rays: DenseNet and MobileNet notebooks | notebook and notebook | notebook | 2 |
| development (core) | NB2 | Lung X-rays: DenseNet and Inception notebooks | notebook and notebook | notebook | 2 |
| development | OLS1 | Checks for a linear regression | only B | R | 1 |
| development | OLS2 | Checks for a linear regression, repaired | only B | R | 1 |
| development | OOD1 | A paper on unknown images and its notebook | paper and notebook | text and notebook | 1 |
| development (core) | OTP1 | One-time passwords: two standards and a Go library | standard and code | text and Go | 2 |
| development (core) | P1 | Network events in Rust: a copy in which old faults are back | changed copy | Rust | 1 |
| development | P2 | A training library: a big copy in which old faults are back | changed copy | Python | 1 |
| development | P3 | A TOML editor: a big copy in which old faults are back | changed copy | Python | 1 |
| development (core) | PA1 | The LoRA paper and its own library | paper and code | text and Python | 1 |
| development | POR1 | The Porter stemmer: C and its PHP port | code and code | C and PHP | 1 |
| development | PPO1 | PPO: a library and one script | code and code | Python | 1 |
| development | PTS1 | A paper on forecasts with patches and its code | paper and code | text and Python | 1 |
| development | PUN1 | Punycode: a standard and the code of the JDK | standard and code | text and Java | 1 |
| development | R1 | Two TOML libraries | code and code | Go | 1 |
| development | R2 | Reinforcement learning: the old and the new library | code and code | Python | 1 |
| development (core) | R3 | Two JSON Schema validators | code and code | Python | 2 |
| development (core) | RG1 | Two ROUGE libraries | code and code | Python | 1 |
| development (core) | S1 | DQN: a library and one script | code and code | Python | 4 |
| development (core) | S2 | Metrics: a copy in which old faults are back | changed copy | Python | 1 |
| development | SAC1 | SAC: a library and one script | code and code | Python | 1 |
| development (core) | SB1 | One library, an old and a new version | changed copy | Python | 1 |
| development | SCA1 | A paper on capsules and a PyTorch version | paper and code | text and Python | 1 |
| development (core) | SEM1 | Version numbers: SemVer and a C library | standard and code | text and C | 2 |
| development (core) | SHL1 | Splitting a command line: Python and its JavaScript port | code and code | Python and JavaScript | 1 |
| development | SHN1 | A neural network library in Crystal | only B | Crystal | 1 |
| development | SIG1 | Clock stability: a handbook and a signal library | standard and code | text and Python | 1 |
| development | SIG2 | Clock stability: the handbook and the repaired library | standard and code | text and Python | 1 |
| development (core) | SM1 | Two small GPT projects | code and code | Python | 2 |
| development | SML1 | Training scores in a Java library | only B | Java | 1 |
| development (core) | SPX1 | A paper about faster agents | only A | text | 2 |
| development | SVP1 | Survival with several causes of failure | only B | Python | 1 |
| development (core) | VA1 | A small image generator (VAE): notebook and script | notebook and code | notebook and Python | 1 |
| development (core) | VAR1 | Running statistics: an article and C# code | paper and code | text and C# | 1 |
| development | WS1 | WebSocket: a standard and a Go library | standard and code | text and Go | 1 |
| development | XXH1 | XxHash: a specification and Rust code | standard and code | text and Rust | 1 |
| handmade | C3 | The same scores in another form | code and code | Python | 1 |
| handmade | C4 | One cause beside harmless differences | code and code | Python | 1 |
| handmade | C5 | Equal results, a wrong question | code and notebook | Python | 1 |
| handmade | C6 | A hidden leak of test data | code and code | Python | 2 |
| handmade | S3 | An invented paper and real training code | paper and code | text and Python | 1 |
<!-- list: end -->
