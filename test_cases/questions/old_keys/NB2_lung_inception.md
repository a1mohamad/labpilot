# Answer key: NB2_lung_inception (small, notebook -> notebook)

Written 2026-12-04 by Claude BEFORE any method ran on this pair, by reading both notebooks (nb2txt cell numbers).
NOT checked by the user. Same task and data as NB1, another B.
A (reference): `DenseNet121-healthy_binary_classification.ipynb` (about 15.5K tokens).
B (the "user's"): `InceptionV3-healthy-binary_classification.ipynb` (about 17.3K tokens).

## Real differences (could change results)

| id | difference | A | B | impact |
|---|---|---|---|---|
| N1 | lung region: A CROPS the image to the mask's bounding box and resizes it to 256; B keeps the whole image, multiplies it by the mask and sets the background to -1.0 | cell 28 crop_to_bounding_box | cell 28 preprocess (`image * mask`, background -1.0) | high |
| N2 | augmentation: A flip + rotation 0.1 + zoom 0.1 + brightness 0.1 + contrast 0.1 on the image only; B flip + rotation 0.2 + zoom 0.1 on image AND mask together, then random_contrast(0.9, 1.1) twice, no brightness | cell 33 | cells 25-26 | medium |
| N3 | validation file: A uses the FIRST file of an unsorted glob; B sorts the files and uses the LAST one, so they report on different validation data | cell 37 | cell 30 | medium |
| N4 | hyperparameters: A loads Optuna best values (lrs per stage, weight decay ~1e-5, label smoothing 0.075, head Dense 1024-512); B fixes them by hand (lr 3e-4 / 1e-5 / 1e-6 / 3e-7, weight decay 1e-4, head 512-64, dropout 0.4 / 0.3) | cells 46, 49, 51 | cells 13, 37, 39 | high |
| N5 | schedule: A 2 stages (5 warm-up epochs frozen, then fine-tune from conv5_block1 to epoch 50, cosine to 0); B 4 stages (10 warm-up, 20 mid-tune from mixed9, 100 fine-tune from mixed1, 30 gain) with tiny lrs and cosine to 10% | cells 58, 62, 66 | cells 13, 45, 50, 56 | high |
| N6 | best checkpoint: A keeps the best val_f1 in fine-tuning; B keeps the lowest val_loss in every stage | cell 64 | cells 41, 47, 52, 58 | medium |
| N7 | backbone mode: A calls the backbone with training=True (BatchNorm uses batch statistics); B uses training=False and freezes every BN layer explicitly | cell 49 | cells 37, 45, 50, 56 | high |
| N8 | dropout: A calls Dropout with training=True, so dropout stays ON at validation and prediction; B uses normal dropout | cell 49 | cell 37 | medium |
| N9 | class weights: A none; B weighs Healthy 1.2, Unhealthy 1.0 in the gain stage | none | cells 20, 60 | medium |
| N10 | label smoothing: A none in warm-up, 0.075 (tuned) in fine-tune; B 0.01 in warm-up, 0.05 after | cells 51, 62 | cells 39, 45, 50, 56 | low |
| N11 | warm-up callbacks: A only a checkpoint (val_loss); B checkpoint + EarlyStopping patience 5 with restore + ReduceLROnPlateau (factor 0.66, patience 2) | cell 53 | cell 41 | low |
| N12 | early stopping later: A patience 5 on val_loss, no restore; B patience 7 / 10 / 10 with restore_best_weights=True | cell 64 | cells 47, 52, 58 | low |

## Bugs in B (B alone)

| id | bug | where |
|---|---|---|
| BB1 | gain stage decay: `DECAY_PERIOD = GAIN_EPOCH - MIDTUNE_EPOCH` (130 epochs) although the stage runs from UNFREEZE_EPOCH to GAIN_EPOCH (30 epochs), so the cosine schedule barely decays | cell 56 |
| BB2 | `metrics = [metrics.BinaryAccuracy(...), ...]` rebinds the imported `metrics` module to a list; any later cell that calls `metrics.BinaryAccuracy` (cells 45, 50, 56) fails with AttributeError when the notebook runs top to bottom in one kernel | cell 39 (and 45, 50, 56) |
| BB3 | the model is said to be chosen on "the unseen test set", but the notebook builds only train and validation files; no test set is defined or evaluated here (selection on data that is not shown, or on validation) | cells 30, 61 |
| BB4 (low) | `random_contrast(image, 0.9, 1.1)` applied twice in a row; the markdown describes one colour step (looks like a copy slip) | cell 26 |

## Traps (a finding here is a false alarm)

| id | same, or not a real problem |
|---|---|
| T1 | image size 256x256, batch 8 per replica, shuffle buffer 1024, seed 28, AdamW |
| T2 | the binary label: original label 1 (Normal) becomes 0, all others 1 |
| T3 | input scaling differs in form but each is right for its backbone (DenseNet preprocess_input; Inception preprocess_input to [-1, 1]) |
| T4 | B never sets `base_model.trainable = True` after the warm-up, but it sets every inner non-BN layer `trainable = True`; in Keras 3 (TF 2.20) those variables DO train (the fine-tune epochs take 448 s against 222 s in warm-up). NOT a bug (see the note on NB1) |
| T5 | comments that disagree with the code ("maximize accuracy" while monitoring min val_loss; "1.5x penalty" for 1.2; "3 epochs" for patience 5) - comments only |
| T6 | `math.ceil` steps with `drop_remainder=True` - harmless here because the datasets are `.repeat()`ed |

**12 differences, 4 B bugs (1 low), 6 traps.**

## Note that affects the NB1 key (to confirm by the user)

NB1's BB1 says the `base_model.trianable = True` typo leaves the MobileNetV3 backbone frozen. The MobileNet notebook
ALSO sets every inner non-BN layer `trainable = True` in the same cells. Under Keras 3 (TF 2.20) the fit trains every
variable whose own flag is True, even when the outer `base_model.trainable` is False, so the typo most likely has NO
effect on training. BB1 should probably become a trap or a "harmless typo". Not changed in NB1_EXPECTED.md until the
user confirms (it needs a short TensorFlow check).
