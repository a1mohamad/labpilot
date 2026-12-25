# SM1: minGPT (A, reference) vs nanoGPT (B) - answer key, written 2026-12-06 by Claude BEFORE any model run.
Used for SCORING only. Places are file:line. "A" = mingpt/model.py or mingpt/trainer.py; "B" = model.py or train.py.

| id | difference | A | B |
|---|---|---|---|
| G1 | dropout: A 0.1 for embeddings, residual and attention; B 0.0 | model.py:110-112 | train.py:55, model.py:115 |
| G2 | bias: A has biases in every Linear and LayerNorm; B bias=False (no biases) | model.py:40-42 | train.py:56, model.py:116 |
| G3 | weight tying: B ties the token embedding to lm_head; A does not | model.py:151 | model.py:138 |
| G4 | learning rate: A constant 3e-4; B max 6e-4 with 2000 warmup steps and cosine decay to 6e-5 | trainer.py:25 | train.py:58, 65-68, 231-242 |
| G5 | batch: A batch_size 64; B micro-batch 12 x 40 accumulation steps | trainer.py:24 | train.py:48-49 |
| G6 | weight decay groups: A never decays Embedding/LayerNorm weights; B decays every tensor with dim >= 2, embeddings included | model.py:227 | model.py:270 |
| G7 | GELU: A NewGELU (tanh approximation); B nn.GELU (exact) | model.py:21, 84 | model.py:83 |
| G8 | precision: B bfloat16/float16 autocast and GradScaler; A float32 | trainer.py (none) | train.py:73, 196 |
