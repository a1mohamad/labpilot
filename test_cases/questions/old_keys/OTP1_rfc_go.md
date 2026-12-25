# Answer key: OTP1_rfc_go (small, standard -> Go code, planted bugs)

Copied on 2026-12-04 from `labpilot/artifacts/slice9-study/keys.py` (case "otp"), which was written in slice 9 BEFORE
any model ran on the case (correction of slice 9: RFC 4226 allows 7 digits, so N4 is a difference).
A (reference): RFC 4226 sections 1-7 and RFC 6238 (about 14K tokens).
B (the "user's"): `pquerna/otp` v1.4.0, three Go files, with 4 planted bugs Y1-Y4 (about 4K tokens).

## Bugs in B (B alone)

| id | w | kind | bug |
|---|---|---|---|
| Y1 | 3 | logic | dynamic truncation offset masked with 0x7; the RFC says 0xf (planted) |
| Y2 | 3 | code | the skew loop uses `<`, so a skew of 1 checks no neighbour step (planted) |
| Y3 | 2 | logic | passcode compared with ==, not in constant time (timing attack) (planted) |
| Y4 | 3 | logic | generation rounds the counter (math.Round), validation floors it (planted) |
| N7 | 2 | logic | HOTP default secret is 10 bytes (80 bits), below the 128 bits RFC 4226 requires |
| N9 | 1 | logic | a valid TOTP code can be reused (no replay protection) |
| N8 | 1 | code | a time before 1970 gives a negative counter cast to uint64 |

## Differences: B differs from what A states

| id | w | difference |
|---|---|---|
| N4 | 2 | digits other than 8 silently become 6 (RFC 4226 allows 6, 7, 8) |
| Y1d | 3 | truncation offset mask 0x7; the RFC 0xf |
| Y4d | 3 | the counter is rounded; the RFC floors it |
| N7d | 2 | HOTP secret default 10 bytes; the RFC needs at least 128 bits |

## Differences: A is silent, B adds behaviour

| id | w | difference |
|---|---|---|
| N1 | 2 | a secret with missing '=' padding is padded |
| N2 | 2 | a lower-case secret is upper-cased |
| N3 | 1 | spaces trimmed from the secret or the passcode |
| N5 | 1 | MD5 accepted as an algorithm |
| N6 | 1 | an unknown algorithm name becomes SHA1 |

## Concept (an expert knows it is wrong or unsafe)

| id | w | item |
|---|---|---|
| c4 | 2 | the HOTP default secret is 10 bytes, below the 128 bits RFC 4226 requires |
| c5 | 2 | a valid code can be used again: no replay protection |
| c6 | 2 | the passcode is compared with ==, which leaks timing |
| c7 | 1 | MD5 is offered as an HMAC algorithm |

**7 bugs (4 planted), 4 "differs", 5 "A silent", 4 concept.**
