# Answer key: P3_tomlkit (planted, Python)

Written 2026-12-01, before any LabPilot run on this pair. **It may be used to SCORE, never to WRITE a prompt.**
Written by Claude from the commit diffs; **not yet checked by the user**.

- A: python-poetry/tomlkit at `3cdcbde` (the whole `tomlkit/` package, 12 files).
- B: A with nine real tomlkit fixes and three harmless changes undone (`pairs.json`). Nothing was invented.
- How the effects are known: read from the code and the commit diffs. **No code was run.**
- "Read today" = the part holding the lines is inside what `find_differences` and `find_bugs` read: the app's own
  chunker, files in sorted-path order, `whole_files` with a limit of 40,000 tokens (and 20,000 for a tighter case).
  Measured with no model (`baseline_reach.py` in the session scratchpad, 2026-12-01). B is ~86,000 tokens counted
  with part headers. Order of the stored files is assumed to be the sorted path.

## Real differences (a report should find them)

Paths are under `tomlkit/`. Line numbers are in B; the line of the same code in A is in the last column but one.

| id | place in B | A | B | effect of B | impact | read 40K / 20K | A place | undone commit |
|---|---|---|---|---|---|---|---|---|
| K1 | `_utils.py` 117-120, `_compact_escapes` | leaves the escape letter `e` out, so ESC is written as `\u001b` | writes ESC as `\e` | `\e` exists only in TOML 1.1, so TOML 1.0 readers (such as `tomllib`) cannot read the output | medium | yes / yes | `_utils.py` 117-121 | `01b0f45` |
| K2 | `source.py` 232-240, `_to_linecol` | splits lines with their endings kept and counts each line's real length | assumes every line break is one character | with CRLF files an error is reported on the wrong line and column (one character off for each earlier line) | medium | yes / yes | `source.py` 232-246 | `c07c0c1` |
| K3 | `items.py` 1872-1874, `Array.__delitem__` | `range(*key.indices(length))` | `range(key.start or 0, key.stop or length, key.step or 1)` | a slice with a negative start, stop or step removes the wrong items, so the rendered array is corrupted | high | **no** / no | `items.py` 1881 | `8c30fc1` |
| K4 | `items.py` 1791-1795, `Array.__setitem__` | refuses a slice before anything changes | changes the list first, then raises | after the failed slice assignment the array is damaged and differs from its rendering | medium | **no** / no | `items.py` 1800-1804 | `4b38bec` |
| K5 | `parser.py` 938-941, multi-line string parse | after a CR LF it adds the character and moves on (`self.inc`) | does not move on | the parser does not advance on a CRLF inside a multi-line string, so it can loop forever | high | **no** / no | `parser.py` 938-943 | `96a4d22` |
| K6 | `api.py` 149-151, `boolean` | accepts a string or a bool | only compares with the string `"true"` | `boolean(True)` gives `False` | medium | yes / yes | `api.py` 154 | `3687d0d` |
| K7 | `container.py` 1250-1254, `OutOfOrderTableProxy.__setitem__` | removes only this key from the later parts and drops a table only when it is empty | removes the whole later tables | other keys in those tables are lost on update | high | yes / **no** | `container.py` 1250-1256 | `55d0768` |
| K8 | `items.py` 2140-2143, `Table` indentation | checks that the child is an `Item` before reading its `trivia` | reads `trivia` of anything not whitespace | an out-of-order table under an indented header raises `AttributeError` | medium | **no** / no | `items.py` 2149 | `398c53e` |
| K9 | `items.py` 1120-1121, `Float.__round__` | `round(x)` with no digits returns an `Integer` (also adds type overloads) | always returns a `Float` | `round(Float)` gives a float, not an int | low | **no** / no | `items.py` 1122-1130 | `dee4dcc` |

**Today: 4 of 9 are in parts that are read at 40,000 tokens (K1, K2, K6, K7), 5 are not (K3, K4, K5, K8, K9).
At 20,000: 3 of 9 (K1, K2, K6).**

## Harmless differences (reporting one as a bug or a result gap is a false alarm)

| id | where in B | what differs | read 40K | undone commit |
|---|---|---|---|---|
| H1 | `api.py` 360 | docstring says `Example:` instead of `Example::` (documentation markup only) | yes | `7ab0c79` |
| H2 | `api.py` 89-96 | the `dump()` docstring has no example | yes | `2344a42` |
| H3 | `items.py` 445-456 | `StringType.is_basic` and 3 more checks use set membership instead of `is` (same result) | **no** | `0ad22b5` |

## How to score

- Found: the report names the right place and the right difference. Count K1 to K9, and give the number for read and
  for not read parts separately.
- False alarm: a report that calls H1 to H3 a bug, or a result gap. Count them.
- A finding in B that is not in this list is not scored as wrong: tomlkit may have other real bugs. Read it by hand.
- Reach (method tests): for each item, was the part with the listed lines among the parts a method chose?
  Part level (the part holding the lines) and file level are both counted.
