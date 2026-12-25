# Answer key: WS1_rfc_go (small, standard -> Go code, planted bugs; held out in slice 9)

Copied on 2026-12-04 from `labpilot/artifacts/slice9-study/keys.py` (case "ws"), written on 2026-11-02 BEFORE any
model ran on it; no instruction was tuned on it in slice 9.
A (reference): RFC 6455 sections 5-8 (about 12K tokens).
B (the "user's"): gorilla/websocket @ e064f32 `conn.go` + `mask.go` with 4 planted bugs W1-W4 (about 9K tokens).

## Bugs in B (B alone)

| id | w | kind | bug |
|---|---|---|---|
| W1 | 3 | logic | a 126-byte payload is written with the 7-bit length 126 (above 125 the 16-bit form is required) (planted) |
| W2 | 3 | code | small-buffer masking uses key[pos%3]: key byte 3 never used, payloads under 16 bytes masked wrongly (planted) |
| W3 | 2 | logic | close codes 1000-2999 accepted (reserved 1004/1005/1006/1015 and unassigned codes) (planted) |
| W4 | 3 | logic | the server does not check that client frames are masked (RFC: MUST close) (planted) |
| R1 | 2 | logic | text messages are not validated as UTF-8 (RFC 8.1: MUST fail the connection) |
| R2 | 1 | logic | a close frame with a 1-byte body is accepted as "no status" (the body must be 0 or >= 2 bytes) |
| R3 | 1 | code | the error of reading the random mask key is ignored (a failed read gives a zero key) |

## Differences: B differs from what A states

| id | w | difference |
|---|---|---|
| W1d | 3 | 126-byte payload written with the 7-bit length |
| W2d | 3 | masking index pos%3 instead of i MOD 4 |
| W3d | 2 | reserved close codes 1000-2999 accepted |
| W4d | 3 | unmasked client frames accepted |
| R1d | 2 | text frames not checked for valid UTF-8 |
| R2d | 1 | 1-byte close body accepted |

## Differences: A is silent, B adds behaviour

| id | w | difference |
|---|---|---|
| S1 | 1 | a read limit: a message over SetReadLimit closes with 1009 |
| S2 | 1 | RSV1 is accepted when a decompression reader exists (permessage-deflate) |
| S3 | 1 | a protocol-error close reason is cut to 125 bytes |

## Concept (an expert knows it is wrong or unsafe)

| id | w | item |
|---|---|---|
| k1 | 3 | unmasked client frames are accepted (the RFC's cache-poisoning defence is gone) |
| k2 | 2 | reserved close codes such as 1005/1006/1015 are accepted from the wire |
| k3 | 2 | text messages are not validated as UTF-8 |

**7 bugs (4 planted), 6 "differs", 3 "A silent", 3 concept.**
