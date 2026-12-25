# Modularization

[Docs home](../README.md)

### Modularization — the whole app, not only `agent/` (rule added 2026-10-15, D45)

*The user asked for this more than once, and it was forgotten. So it is a rule for every session. The point is a well-built APP; a big file is only one sign of a problem.*

**Say which file a new piece goes in BEFORE you write it.** Five points:

1. **Layers.** Shared, then adapters, then core, then entry. A new package gets its layer on the day it is made (`tests/unit/test_architecture.py`; [the four layers](../development/architecture-layers.md)).
2. **One front door for each package.** Other code imports from `labpilot.<package>`, never from one of its files.
3. **One reason to change for each file.** Ask: "when X changes, how many files do I touch?" Two jobs in one file means two files. More than about 400 lines is a sign to look, not a rule; the files that may be longer are named in the architecture test.
4. **Contracts live alone.** Value objects and error types sit in small files that import nothing from their package.
5. **Wiring is split by job too.** `agent/` is core, so `api/` hands it every function it needs (D7). A big file grows back exactly there, so these functions are not collected in one place.

**In `labpilot/agent/`:** `state.py` holds the state, every node has its own file and is a factory (it gets its functions from outside), `route.py` holds the choices between the nodes, and `graph.py` only connects. A node written inside `build_graph` is a mistake, not a shortcut.

**Names:** a function in a package's front door must not have the name of one of its files. It hides the file, and nothing warns you.

The first check of the whole app (2026-10-18) and what it repaired → [the archive](../archive/rules/modularization.md).
