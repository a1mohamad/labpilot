# The three kinds of models

[Docs home](../README.md)

LabPilot uses three kinds of models. They need three different plans for the day when one of them is gone.

| kind | its job | does it leave something behind? | when it fails | page |
|---|---|---|---|---|
| **writer** | reads a prompt, writes text | no | the next model is asked | [routing](../step2/33-slice-11-routing.md) |
| **reranker** | puts found pieces in order | no | the next one; at the end the pieces keep the order of the search | [rerankers](reranker-chain.md) |
| **embedder** | turns text into a vector | **yes: the vectors in the database** | the work must be embedded again with another model | [embedders](embedder-chain.md) |

**Why the embedder is different.** Two vectors can be compared only when the same model made both. So a stored work is tied to its embedder, and every later question about it needs the same one.

There is a fourth, small kind: the **decision models**. They write no text, they choose from a fixed list → [D182 and D204](../step2/41-the-redesign.md#the-jobs-of-the-decision-models-d182), [Jev](jev.md).

## One door for all writers

All calls to writers go through `LLMClient.generate(prompt)`. Nothing else in the code talks to a provider, because free models come and go every week, and a change of provider must touch one file.

- The result (`LLMResult`) carries the text, which model wrote it, which ones failed before it and why, and the tokens. The page can show that.
- `AllFreeTiersExhausted` (nobody answered) is another error than `LLMError` (one tier failed).
- A new thing goes into this door only when it is true for every provider.

**Which model is best** is not decided on this page any more. Each model has a strength from 1 to 5 (D196), its speed, and its results on our own tasks; the order follows from them.
The list of September with 40 models and their scores → [the archive](../archive/llm/chains.md), and how they were ranked in August → [model ranking](../archive/llm/model-ranking.md).

**Modal** ($30 of credit) is not a writer here. It is kept for the fine-tuned model of Step 4.
