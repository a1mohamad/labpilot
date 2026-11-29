# Answer key: R1_go_toml (real, Go)

Written 2026-11-28, before any LabPilot run. A: BurntSushi/toml `d733fc5` (all Go except tests; it keeps the
test-runner helper `internal/toml-test`). B: pelletier/go-toml `686c980`, **top folder only**. Found by searching
and reading both sides. **This key is NOT complete**, and nothing was run.

**Important limit:** go-toml's parser lives in `unstable/`, which is not in B. So B has no tokenizer or parser.
Parsing rules (TOML version, nesting depth, error texts of bad syntax) are NOT in this key, and a finding like
"B has no parser" is a fact about our file selection, not a difference between the libraries.

## Real differences (a report should find them)

| id | impact | difference | A | B | B place read today |
|---|---|---|---|---|---|
| K1 | high | A returns `MetaData` from decoding (`IsDefined`, `Keys`, `Undecoded`); B has nothing like it | `decode.go:35` `func Decode(data string, v any) (MetaData, error) {`<br>`meta.go:82` `func (md *MetaData) Undecoded() []Key {` | nothing matches `type MetaData\|func.*Undecoded\|func.*IsDefined` (searched: all of B) | - (B has nothing) |
| K2 | high | Unknown keys: A lets the caller list them with `Undecoded()`; B can instead refuse them with `DisallowUnknownFields` and `StrictMissingError` | `meta.go:82` `func (md *MetaData) Undecoded() []Key {` | `errors.go:31` `type StrictMissingError struct {` | yes |
| K3 | medium | A can delay decoding of a value (`Primitive`, `PrimitiveDecode`); B has no such type | `decode.go:71` `type Primitive struct {`<br>`decode.go:200` `func (md *MetaData) PrimitiveDecode(` | nothing matches `type Primitive\b\|PrimitiveDecode` (searched: all of B) | - (B has nothing) |
| K4 | high | A parses a string such as "5s" into `time.Duration`; B has no such parsing | `decode.go:490` `dur, err := time.ParseDuration(s)` | nothing matches `ParseDuration` (searched: all of B) | - (B has nothing) |
| K5 | high | An integer into a float field: A refuses a value outside the exact range (2^53-1 for float64); B stores an approximation | `decode.go:80` `maxSafeFloat64Int = int64(9007199254740991)`<br>`decode.go:475` `return md.parseErr(errUnsafeFloat{` | `unmarshaler.go:1753` `represent (approximately) numbers beyond the int64 range.` | **no** |
| K6 | high | Custom decoding: A calls `UnmarshalTOML(any)` by default with the decoded value; B's interface is off unless `EnableUnmarshalerInterface` is called, and it gets raw TOML bytes | `decode.go:21` `UnmarshalTOML(any) error` | `unmarshaler.go:125` `func (d *Decoder) EnableUnmarshalerInterface() *Decoder {`<br>`unmarshaler.go:114` `The UnmarshalTOML method receives raw TOML bytes:` | **no** |
| K7 | high | Custom encoding: A calls `MarshalTOML` by default; B only after `EnableMarshalerInterface` | `encode.go:232` `s, err := v.MarshalTOML()` | `marshaler.go:168` `func (enc *Encoder) EnableMarshalerInterface() *Encoder {` | yes |
| K8 | medium | Dates without a time zone: A uses `time.Time` with special locations; B has its own types `LocalDate`, `LocalTime`, `LocalDateTime` | `parse.go:348` `internal.LocalDatetime}` | `localtime.go:90` `type LocalDateTime struct {` | yes |
| K9 | medium | Indentation: A indents the keys of nested tables by default; B has this off unless `SetIndentTables` is used | `encode.go:749` `return strings.Repeat(enc.Indent, len(key)-1)` | `marshaler.go:105` `func (enc *Encoder) SetIndentTables(indent bool) *Encoder {` | yes |
| K10 | low | B's encoder has more options (inline tables, multiline arrays, comments from struct tags); A has none of these setters | `encode.go:129` `type Encoder struct {` | `marshaler.go:79` `func (enc *Encoder) SetTablesInline(inline bool) *Encoder {`<br>`marshaler.go:91` `func (enc *Encoder) SetArraysMultiline(multiline bool) *Encoder {` | yes |
| K11 | medium | A can set the maximum nesting depth of a document (`Decoder.MaxDepth`, default 128); B's public decoder has no such setting (B's parser is outside this folder) | `decode.go:127` `return &Decoder{r: r, maxDepth: 128}` | nothing matches `MaxDepth` (searched: all of B) | - (B has nothing) |

**11 items.** B place read today: 5 · not read: 2 · B has nothing to read: 4.

## The same, or harmless (a report that calls one a difference is a false alarm)

| id | what | A | B |
|---|---|---|---|
| S1 | Both match a TOML key to a struct field without caring about capital letters | `decode.go:323` `strings.EqualFold(ff.name, key)` | `unmarshaler.go:2319` `p.byFold[strings.ToLower(name)]` |
| S2 | Both refuse an integer that does not fit the target integer type | `decode.go:507` `if rv.OverflowInt(num) {` | `unmarshaler.go:1774` `if v.OverflowInt(i) {` |
| S3 | Both write map keys in sorted order | `encode.go:415` `sort.Slice(mapKeys` | `marshaler.go:1116` `slices.SortFunc(entries` |
| S4 | The default indent text is two spaces on both sides | `encode.go:137` `Indent: "  "` | `marshaler.go:69` `indentSymbol: "  ",` |

## How to score

- Found: the report names the right difference and the right place. Report the count for "read", "not read" and
  "B has nothing" separately.
- A finding that is not in this key is **checked by hand**, never counted as wrong by default.
- "Read today" means the B file of every quote is inside the 40,000 tokens of B that `find_differences` and
  `find_bugs` read (the code of `ad1049d`, `whole_files`; no model was called).
- **The key may be used to SCORE, never to WRITE a prompt.**
