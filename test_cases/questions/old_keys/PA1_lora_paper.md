# PA1: LoRA paper (A, arXiv 2106.09685v2, sections 1-8 + appendix D) vs loralib (B) - answer key, written 2026-12-06
# by Claude BEFORE any model run. Used for SCORING only. A lines are in A_lora_paper.md as stored.

| id | difference | A | B |
|---|---|---|---|
| L1 | init: paper A ~ random Gaussian, B = 0; loralib Linear/Merged/Conv: A kaiming_uniform(a=sqrt 5), B = 0 (the code says it differs from the paper) | 208-209 | layers.py:124-125, 200-201, 272-273 |
| L2 | Embedding layer: the init is reversed (A zeros, B normal) | 208-209 | layers.py:59-60 |
| L3 | scaling: paper sets alpha to the first r tried (scale alpha/r); loralib default lora_alpha=1 (and r=0, LoRA off) | 209-213 | layers.py:39, 96-97, 112 |
| L4 | lora_dropout on the input of the low-rank branch (B); the paper's method does not place a dropout there (appendix D gives only a dropout probability) | 841 | layers.py:23-26, 149 |
| L5 | where LoRA goes: paper adapts attention weights (Wq, Wv), MLP frozen; loralib MergedLinear enable_lora defaults to [False] | 238, 247 | layers.py:164 |
| L6 | biases: paper leaves biases to future work; loralib can train biases (bias='all' or 'lora_only') | 242 | utils.py:13-30 |
| L7 | merge: paper merges W0 + BA for deployment; loralib merges automatically when the layer goes to eval mode and unmerges in train mode | 223 | layers.py:127-141 |
| L8 | loralib adds LoRA to convolutions (ConvLoRA) and a fan_in_fan_out transpose; the paper studies dense layers only | 194 | layers.py:246-300, 99, 116-117 |
