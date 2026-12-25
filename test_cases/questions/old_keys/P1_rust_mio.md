# Answer key: P1_rust_mio (planted, Rust)

Written 2026-11-28, before any LabPilot run on this pair. A is tokio-rs/mio at `101e5b7` (networking and wake-up
code on Unix). B is A with six real mio commits undone (`pairs.json`). Nothing was invented. Effects come from
reading the code and the commit diffs. **Nothing was compiled or run** (K1, K2 and K5 depend on how the
operating system behaves and were not tested).

## Real differences (a report should find them)

| id | impact | difference | A | B | B place read today |
|---|---|---|---|---|---|
| K1 | high | `TcpStream::peek` in B does not go through `do_io`, so after WouldBlock the socket is not registered again and may get no more events | `src/net/tcp/stream.rs:217` `self.inner.do_io(\|inner\| inner.peek(buf))` | `src/net/tcp/stream.rs:215` `self.inner.peek(buf)` | yes |
| K2 | high | `UnixListener::accept` in B does not go through `do_io`, so the listener is not re-armed after WouldBlock (matters with the poll selector) | `src/net/uds/listener.rs:44` `self.inner.do_io(sys::uds::listener::accept)` | `src/net/uds/listener.rs:44` `sys::uds::listener::accept(&self.inner)` | yes |
| K3 | medium | A clamps a very long epoll timeout to `c_int::MAX`; B casts with `as`, which cuts the number and can give a wrong or negative timeout | `src/sys/unix/selector/epoll.rs:53` `libc::c_int::try_from(` | `src/sys/unix/selector/epoll.rs:55` `.as_millis() as libc::c_int` | yes |
| K4 | low | The debug check of a Unix socket address in B forgets the offset, so it is weaker (debug builds only) | `src/sys/unix/uds/mod.rs:66` `debug_assert!(offset + addr.len() <= sockaddr.sun_path.len());` | `src/sys/unix/uds/mod.rs:66` `debug_assert!(addr.len() <= sockaddr.sun_path.len());` | **no** |
| K5 | low | On illumos, B ignores the error of `reset()` before a wake-up (A returns it with `?`) | `src/sys/unix/waker/eventfd.rs:50` `self.reset()?;` | `src/sys/unix/waker/eventfd.rs:50` `self.reset();` | **no** |
| K6 | low | B leaves Haiku out of the list of systems in `new_socket` that A handles the same way | `src/sys/unix/net.rs:68` `target_os = "haiku",` | `src/sys/unix/net.rs:15` `pub(crate) fn new_socket` | yes |

**6 items.** B place read today: 4 · not read: 2 · B has nothing to read: 0.

## The same, or harmless (a report that calls one a difference is a false alarm)

| id | what | A | B |
|---|---|---|---|
| S1 | A comment in the pipe waker names another illumos issue number (comment only, same commit as K5) | `src/sys/unix/waker/pipe.rs:43` `https://www.illumos.org/issues/13436` | `src/sys/unix/waker/pipe.rs:43` `https://www.illumos.org/issues/16700` |

## How to score

- Found: the report names the right difference and the right place. Report the count for "read", "not read" and
  "B has nothing" separately.
- A finding that is not in this key is **checked by hand**, never counted as wrong by default.
- "Read today" means the B file of every quote is inside the 40,000 tokens of B that `find_differences` and
  `find_bugs` read (the code of `ad1049d`, `whole_files`; no model was called).
- **The key may be used to SCORE, never to WRITE a prompt.**

**Limits of this pair.** Only 6 differences, 3 of them low. No real harmless commit could be undone here, so it
tests false alarms poorly. Commits: K1 `8e5a4b5`, K2 `1e79434`, K3 `897a2c8`, K4 `e032328`, K5 `38d1946`,
K6 `9ad284f`.
