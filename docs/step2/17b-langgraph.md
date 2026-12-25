# LangGraph: what we learned (slices 2 and 3)

[Docs home](../README.md)

*LangGraph is the library that runs our steps in order. A **node** is one step: a plain Python function. An **edge** is an arrow between two steps. The **state** is one dictionary that goes from step to step.
These rules were tried by hand in small scripts (`examples/langgraph/`) and are still used. The lessons themselves → [slice 2](../archive/step2/17b-slice-2.md), [slice 3](../archive/step2/17c-slice-3.md).*

## The state

- A node gets the WHOLE state and returns ONLY what it changed.
- By default a new value replaces the old one. A list that must grow needs a rule: `history: Annotated[list[str], operator.add]`. Then a node returns only its NEW items; if it also returns the old ones, they stand there twice.
- **Two steps that run together and write the same key without such a rule stop with `InvalidUpdateError`.** One after the other there is no error: the first value is silently lost.
- **A key that is not in the `State` class is ignored without a word.** A typing mistake looks like "nothing happened".
- A node can read a key only when somebody wrote it: the input, an earlier step, the saved chat, or an "add" rule (it starts with an empty list).

## The arrows

- **A conditional edge** is a small function that returns the NAME of the next step. A wrong name ends the run with one log line and no error. A missing arrow ends it with no line at all.
- Several arrows out of one step start all of them together. The step after them must wait for ALL: `add_edge(["a", "b"], "join")`. Two single arrows into one step would run it twice, the first time with old data.
- Steps that run together take as long as the slowest one. A toy with two steps of 1 second: 2.0 s one after the other, 1.0 s together.
- A loop is an arrow back to an earlier step. It needs a hard end: we count the turns, and `recursion_limit` stands behind it (`MAX_STEPS` in `agent/graph.py`).

## Functions from outside

A node may not import the database or a model. So `make_gate_node(gate)` gets the function and returns the node, which remembers it (a "closure"). A test gives a false function, the product the real one, and the node never changes.

## Traps in tests and imports

- A test must replace a name in the module that USES it, not where it was written.
- Files inside a package import each other directly; code outside imports from the front door. The other way round Python runs in a circle.
- To prove that two steps really run together, let both wait at a `threading.Barrier(2)`: one after the other can never pass it. No `sleep` is needed.

## Small faults seen in October

All are repaired or gone with later work, except one: the same idea is spelled `a`/`b`, `A`/`B` and `a_id`/`b_id` in different places.
