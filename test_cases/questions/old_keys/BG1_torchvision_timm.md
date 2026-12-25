# BG1: torchvision ResNet + reference recipe (A) vs timm ResNet + train.py (B) - answer key, written 2026-12-06 by
# Claude BEFORE any model run. Used for SCORING only. Defaults only (no command-line overrides).

| id | difference | A | B |
|---|---|---|---|
| T1 | zero-init of the last BN in each residual block: A zero_init_residual=False; B zero_init_last=True | torchvision/models/resnet.py:172, 218 | timm/models/resnet.py:507, 636 |
| T2 | epochs: A 90; B 300 | references/classification/train.py:404 | train.py:276 |
| T3 | LR schedule: A step every 30 epochs x0.1, no warmup; B cosine with 5 warmup epochs from 1e-5 | train.py:443-444, 449-450 | train.py:239, 272, 290 |
| T4 | LR value: A lr 0.1 fixed; B lr = lr_base 0.1 x global_batch/256 | train.py:409 | train.py:246-248, 1111-1117 |
| T5 | weight decay: A 1e-4; B 2e-5 | train.py:412 | train.py:223 |
| T6 | label smoothing: A 0.0; B 0.1 for classification | train.py:439 | train.py:404, 665-666 |
| T7 | colour jitter: B 0.4; A none | references/classification/presets.py:45 | train.py:315, timm/data/transforms_factory.py:206 |
| T8 | train interpolation: A bilinear; B random | train.py:504, presets.py:27 | train.py:406 |
| T9 | batch size: A 32 per GPU; B 128 | train.py:402 | train.py:166 |
