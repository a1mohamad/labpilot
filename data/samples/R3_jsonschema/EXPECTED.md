# Answer key: R3_jsonschema (real, Python)

Written 2026-12-01, before any LabPilot run on this pair. **It may be used to SCORE, never to WRITE a prompt.**
Written by Claude from the code of both libraries; **not yet checked by the user, and not complete**: a real pair has
more differences than are listed. A finding that is not in this list is not wrong; read it by hand.

- A: python-jsonschema/jsonschema at `64b62de` (the `jsonschema/` package, 12 files, the reference Python implementation).
- B: horejsek/python-fastjsonschema at `5902aeb` (the `fastjsonschema/` package, 11 files). It is a separate
  library that compiles a schema into Python code. Nothing was invented, and **no code was run**: every item is
  read from the code of A and B.
- "Read today" = the part holding the lines is inside what the app reads of B (the app's own chunker, sorted
  path order, `whole_files`, no model, 2026-12-01). **B is ~39,100 tokens with part headers, so it fits the 40,000
  limit: every part is read at 40,000.** This pair is a **control for a small B**: a method must not do worse than
  reading everything. At 20,000 some parts are not read.
- Both sides are over 28,000 tokens (A ~50,000), so today the claims step gives no claims for A.

## Real differences (a report should find them)

Line numbers are in B (the place where B does it, or would have to do it) and in A.

| id | place in B | A | B | effect of B | impact | read 40K / 20K | A place |
|---|---|---|---|---|---|---|---|
| D1 | `__init__.py` 375-390 (draft choice) | has `Draft3Validator` | has drafts 04, 06, 07 and 2019 only | a Draft 3 schema is not supported | low | yes / yes | `validators.py` 604 |
| D2 | `draft2019.py` (keywords it adds) | has `unevaluatedProperties` and `unevaluatedItems` | has no such keyword; the code runs only the keywords it knows, so they are ignored | a schema that relies on them is accepted for data that A refuses | high | yes / **no** | `_keywords.py` 394, 412 |
| D3 | `draft2019.py`, `__init__.py` 375-390 | has Draft 2020-12 with `prefixItems` | has no 2020-12 and no `prefixItems` | `prefixItems` is ignored, so tuple-like arrays are not checked | high | yes / yes (the draft choice is read) | `validators.py` 815, `_keywords.py` 446 |
| D4 | `draft2019.py` | has `$dynamicRef` and `$recursiveRef` | has neither | recursive or extendable schemas are not resolved as A does | medium | yes / **no** | `_keywords.py` 279 |
| D5 | `__init__.py` 145-180 (`use_default`) | never changes the data it validates | `use_default=True` by default: it writes `default` values into the data | the data that was checked is changed as a side effect | medium | yes / yes | no such code |
| D6 | `__init__.py` 145-190 (`fast_fail`) | `iter_errors` gives all errors; `best_match` picks one | `fast_fail=True` by default: it raises on the first error | the user sees one problem at a time unless `fast_fail=False` | medium | yes / yes | `validators.py` 352, `exceptions.py` 482 |
| D7 | `draft04.py` 334-360 (`generate_format`) | checks `format` only when a format checker is passed | checks the formats it knows by default (`use_formats=True`) | the same schema and data can pass in A and fail in B | medium | yes / yes | `validators.py` 239 |
| D8 | `__init__.py` 180-300 (`compile`) | has `check_schema`, which checks a schema against its metaschema | has no such step | an invalid schema is not refused as A refuses it | medium | yes / yes | `validators.py` 310 |
| D9 | `generator.py` 196-202 | ignores the siblings of `$ref` only for drafts 3 to 7; 2019-09 and 2020-12 apply them | ignores the siblings of `$ref` for every draft, also 2019 | keywords next to `$ref` are not checked in a 2019 schema | medium | yes / **no** | `validators.py` 635-763, `_legacy_keywords.py` 9 |

**Today at 40,000: all 9 are in parts that are read. At 20,000: 6 of 9 (D1, D3, D5, D6, D7, D8).**

## Design differences (reporting one as a bug is a false alarm)

| id | what differs | why it is not a defect |
|---|---|---|
| F1 | B compiles a schema into Python source and runs it; A interprets the schema each time | a design choice of speed, the main purpose of B |
| F2 | different exception classes and fields (`JsonSchemaValueException` against `ValidationError`) | two independent libraries |

## How to score

- Found: the report names the right place and the right difference. Count D1 to D9.
- False alarm: a report that calls F1 or F2 a bug. Count them.
- Reach (method tests): for each item, was the part with the listed lines among the parts a method chose? For D2 to D4
  the needed code in B is where B *would* do it (`draft2019.py` and the draft choice), and the needed code in A is
  the keyword itself. Part level and file level are both counted.
