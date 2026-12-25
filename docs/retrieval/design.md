# Search: the ideas behind it

[Docs home](../README.md)

*The reasons that were found in the first lessons (August and September) and still hold. How the search runs today → [the search](../step1/ask-path.md). The first text, with the ideas that were replaced (a fixed checklist, a table of all
similarities), is in [the archive](../archive/retrieval/design.md).*

### The user's question is not the search query

```
bad   "Compare these and explain why the results diverge."
good  "learning rate of 3e-4 with cosine decay"
```

A question is a request, and a piece of code is a statement, so their vectors are far apart. A vague question finds general text: a README that says "we compare our results with the paper" stands before `train.py`, line 6.

> **Search with text that looks like the thing you want to find.**

This is one reason why LabPilot is an agent and not one call.

### Where good search texts come from

| source | example |
|---|---|
| what the reference says | a claim of the paper: "gradients are clipped at norm 1.0" |
| what a model knows about such problems | "why does training explode?" → learning rate, clipping, `log(0)`, normalization |
| names in the file map | `clip_grad_norm_`, `CLIP_NORM` |

The model knows **what usually causes this**, and the search shows **what YOUR code does**. Neither can answer alone.

**A fixed list of topics was the first idea, and it was wrong:** "optimizer, batch size, loss" is only machine learning. LabPilot must also work for a physics paper and a C++ program. The lesson was found late, because the only test pair was machine learning.

### Do not search when you can read

Search exists because something does not fit. When it fits, a search can only hide the line you need. Add up everything that you would send; if it fits, send it all.

### A bug cannot be searched

A search needs a text to look for, and nobody knows the bug yet. So bugs are found by READING the places that matter, not by searching.

**What one work alone can show, and what needs two:**

| one work is enough | two works are needed |
|---|---|
| `optimizer.zero_grad()` is missing | the rate is 1e-3 and should be 3e-4 |
| the two arguments of a loss are in the wrong order | the batch size should be 256 |
| the test data is shuffled, or used for training | the 500 warm-up steps are missing |

The left side is wrong for everybody; the right side is wrong only beside the reference. With one work the honest words are "this is unusual", not "this is wrong".

**A search never finds a typing mistake.** The vectors of `lr=1e-3` and `lr=1e-4` are almost the same. The search brings the line; the judgment is the job of the model, or of code that compares the settings.

### Look in both directions

Most differences are not a value that is wrong. They are things that the paper never says and the code decides alone. So the question "what does B do that A never mentions?" is asked too (the tool "compare", [D173](../step2/41-the-redesign.md#the-tools-d173)).

### Claims, when A is a paper

A claim must be checkable in code, hold ONE fact, and keep its place in the paper. "lr 3e-4 with cosine decay and 500 warm-up steps" is three claims; as one, a half match looks like a match and two differences are lost → [claims](../step2/23-claims.md).

### A search is changed by measuring

Name the collection of texts beside every number, and ask how many of the known places are reached, not if the search text reads well. The results of Step 1 → [measurements](../step1/measurements.md).
