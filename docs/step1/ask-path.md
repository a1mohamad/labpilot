# The search: how LabPilot finds code

[Docs home](../README.md)

*What happens when the agent looks for a piece of code or text by its meaning. As it is in the code on 2026-12-25 (`api/side_search.py`). Until October this page held the way of a whole question ("the ask path");
the way of a question is on [the redesign](../step2/41-the-redesign.md#the-flow-d171) now. The decisions of Step 1, sections 1 to 16 with their numbers (code comments cite them), are whole in [the archive](../archive/step1/ask-path.md).*

## The steps

1. **The agent writes one or a few searches** and may name the files to look in. Example: "gradient clipping norm" in `train.py`.
2. **All searches become vectors in ONE call** of the embedder that made this work's vectors. When it fails twice, only the words are searched.
3. **Two lists for each search,** at most 50 pieces each: by meaning (the nearest vectors) and by words (BM25).
4. **The two lists become one:** `0.85 x meaning + 0.15 x words`, both first brought to the range 0 to 1.
5. **Several searches become one list:** a piece that several searches find goes up (`1 / (60 + place)`, added).
6. **Only in the first round** a reranker reads the first 20 and puts them in a better order (D203).
7. The best 8 pieces of a side are opened in the first round, the best 5 in a later search.

A piece only says WHERE to look. The tools then read the real file (D201).

## What holds, and why

- **Upload and question are two different things.** A file is cut, embedded and stored once; a question only reads. Without that, every question about a big repository would take minutes.
- **What fits is read whole.** A search can hide the one line that matters. Up to 30,000 tokens for both works together nothing is searched (D205).
- **Each side is searched alone.** One common list can give all places to one side.
- **A search text looks like the thing it wants to find.** "Why do the results differ?" finds the README, "learning rate 3e-4" finds the line.
- **Search for one answer, rerank once,** against the question and not once for each search.
- **A question about "50" must say 50 of WHAT.** All limits here are for one side.
- **The page must be able to say "it is not there" and "I did not look there".** The answer names what was not checked.

## Time

- An upload: about 0.03 s for each piece of our own work, plus the embedder. Codestral takes about 554,000 tokens a minute, 11 times more than its published limit; Google keeps its limit exactly.
- An upload over 2 minutes is shown to the person before it starts; over 6 minutes the faster embedders are asked first.
- A search on the real database: 3 to 11 ms for 335 to 1,387 pieces. One way to the database and back over the VPN takes about 350 ms.

**A lesson:** the limit that a provider publishes says what it will REFUSE. It does not say how fast it is.
