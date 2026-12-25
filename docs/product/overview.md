# Product overview

[Docs home](../README.md)

## Project Overview

LabPilot compares two works, a **reference** (A: a paper or original code) and a **subject** (B: the code that you built). It explains **why their results differ** and proposes the next experiment.

It is a portfolio project, made to learn four things: **RAG** (search beside a model), **vector databases**, **agents** (with MCP), and **fine-tuning**.

### What it can answer

| you give | you can ask |
|---|---|
| nothing | a question about code or machine learning |
| only A | explain it. LabPilot does not look for bugs in your reference (D106) |
| only B | explain it, find bugs, read its results, say what to improve |
| A and B | why do the results differ? what is different? which is better? |

A and B can be a file, a notebook, a zip or a git address. A paper can be a PDF, a Word file or text. The languages may differ: Python against C++ is a fair comparison.

### What a good answer has

1. The real cause first, with its proof: the line of A, the line of B, and how it changes the result.
2. Other differences that can move the result.
3. What the code had to decide alone, because the paper does not say it.
4. What could not be checked.
5. One next experiment.

**And it is honest:** "I found no real bug" is a full answer → [the honest investigator, D199](../step2/41-the-redesign.md#the-honest-investigator-d199).

### Files are kept, the question changes

A file is uploaded once, cut and stored; that is slow. A question comes with every message; that is quick. So a chat can start without files, get B at the third message and A at the fifth.

- **The question is also a search text.** An empty box is never sent. The page puts a first question in the box, and the person sees and may change it.
- Those first questions have a version number, because other words find other pieces.

### Why two works stay the main thing

"Chat about your code" is what every other tool does. "It explains why your copy of a paper gives other numbers" is special, and it asks for the hard parts: aligning two works, a gate, checking causes. Zero or one file are extra uses that come for free.
A third place, for the official code of the paper, may come with [web search](web-search-and-mcp.md).

### Edge cases to handle explicitly

- **Two works that do not belong together** → [the gate](../step2/28-slice-8-gate.md) stops and shows both summaries.
- **A work that does only half of the paper** is the normal case, not an error.
- **A big repository** is never put into a prompt as a whole → the agent chooses the places.
- **Two languages:** the same idea looks different. The comparison looks at what the code does.
- **The fine-tuned model** of Step 4 is a demonstration. It never answers in the real product.
