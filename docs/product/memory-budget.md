# Memory budget

[Docs home](../README.md)

### Memory budget — Render free tier, 512MB

The free server has 512 MB of memory for the whole program. More than that does not make it slow, it **kills** it.

| measured in the real container (2026-09-23) | memory |
|---|---|
| nothing happens | 52 MiB |
| after an upload of 928 pieces | 74 MiB |
| LangGraph, when it is imported | about 55 MB more, at most |

So there is room. The first guess was 290 to 370 MB, about 6 times too much ([the archive](../archive/product/memory-budget.md), [slice 0](../step2/10-slice-0-memory.md)). **The redesign loads the whole files of a question into memory** (a side may be up to
20 MB of text); its memory was never measured. Do it before the deployment.

**Rules that keep it so**

1. **Never install `torch`** (300 to 500 MB). For a small local model use ONNX.
2. LangChain only for small parts: splitters and model interfaces.
3. An upload is read and stored in groups, never as one list.
4. The local reranker (about 120 MB) is not in the container. The old reason, no room, was wrong; it stays out because it was worse than no reranker (0.472 against 0.608).

**Two facts about Render:** a free server sleeps when nobody uses it and starts slowly; and an upload runs in the same program as the answers, so a long upload takes room and time from them.
