# Answer key: NB1_lung_notebooks (real, notebooks)

Written 2026-12-03 by Claude BEFORE any method ran on this pair, by reading both notebooks. NOT checked by the user.
A (reference): `research/binary-healthy_unhealthy/densenet/DenseNet121-healthy_binary_classification.ipynb`.
B (the "user's"): `research/binary-healthy_unhealthy/MobileNetV3-healthy-binary_classification.ipynb`.
Same task (healthy vs unhealthy chest X-ray), same TFRecords. 28% of B's lines are also in A (a partial copy).
"cell N" is the cell number of the notebook (nb2txt numbering).

## Real differences (could change results)

| id | difference | A | B |
|---|---|---|---|
| N1 | lung region: A CROPS the image to the mask's bounding box (+10% margin) and resizes; B MULTIPLIES the image by the mask (background set to 0, no crop) | cell 28 lung_roi_preprocess | preprocess (image * mask) |
| N2 | augmentation: A rotation 0.1 + zoom 0.1 + brightness/contrast 0.1 on the image only; B rotation 0.2 + zoom 0.1 applied to image AND mask together, plus tf.image contrast/brightness | cell 33 | geometric_aug, augment |
| N3 | validation shard: A uses the FIRST file of an unsorted glob as validation; B sorts the files and uses the LAST one, so the two report on different validation data | cell 37 | all_files sorted, [-1:] |
| N4 | hyperparameters: A loads Optuna best values (lr per stage, weight decay, label smoothing, dense head); B fixes them by hand (lr 3e-4, wd 1e-4, head 512-64, dropout 0.4/0.3) | cells 46, 49, 51 | config cell, lung_mobilenet_model |
| N5 | training schedule: A two stages (5 warm-up epochs frozen, then fine-tune from conv5_block1 to epoch 50, cosine to 0); B four stages (10 warm-up, mid-tune 20 from expanded_conv_12, full unfreeze 100 epochs, then more) with tiny lrs (1e-5, 1e-6, 3e-7) | cells 17, 55, 62, 66 | INITIAL/MIDTUNE/UNFREEZE/GAIN/FINAL_EPOCH |
| N6 | best checkpoint: A keeps the best val_f1 in fine-tuning; B keeps the lowest val_loss | cell 64 | checkpoint_cb monitor val_loss |
| N7 | backbone mode: A calls the backbone with training=True (BatchNorm uses batch statistics even when frozen); B uses training=False | cell 49 `base_model(inputs, training=True)` | `base_model(inputs, training= False)` |
| N8 | dropout: A calls Dropout with training=True, so dropout stays ON at validation and prediction; B uses normal dropout | cell 49 `dropout(x, training=True)` | tfl.Dropout(0.4)(fc1) |
| N9 | B's backbone is never really unfrozen: `base_model.trianable = True` is a typo and base_model.trainable stays False from the warm-up, so only the head trains; A sets base_model.trainable = True | cell 58 unfreeze_backbone | mid-tune and later stages (`trianable`) |
| N10 | B's 4th stage loads `final_mobilenet_path2`, but the 3rd stage saved to `final_mobilenet_path`, so it continues from a different (old) file | - | stage 4 load_model(final_mobilenet_path2) |
| N11 | label smoothing: A one tuned value in fine-tuning (none in warm-up); B 0.01 in warm-up and 0.05 after | cell 62 | losses in each stage |
| N12 | early stopping: A patience 5 on val_loss, no restore (relies on the val_f1 checkpoint); B patience 3 / 7 / 12 with restore_best_weights=True, plus ReduceLROnPlateau in warm-up | cell 64 | each stage's callbacks |

## Bugs in B (for the bug hunt; B alone)

| id | bug | where |
|---|---|---|
| BB1 | `base_model.trianable = True` typo: the backbone stays frozen, fine-tuning trains only the head (same as N9) | stages after warm-up |
| BB2 | `tf.image.random_brightness(image, 0.95, 1.2)`: the 2nd argument is max_delta (0.95 on a 0-255 image is almost nothing) and the 3rd is the seed, so the brightness augmentation does nearly nothing | augment |
| BB3 | stage 4 loads `final_mobilenet_path2`, which stage 3 never wrote (same as N10) | stage 4 |
| BB4 | stage 4 decay steps use FINAL_EPOCH - MIDTUNE_EPOCH although that stage runs from UNFREEZE_EPOCH to GAIN_EPOCH (low) | stage 4 cosine_decay |

## Traps: the same on both sides

| id | same |
|---|---|
| T1 | image size 256x256, batch 8 per replica, shuffle buffer 1024, seed 28, AdamW optimizer |
| T2 | the binary label: original label 1 (normal) becomes 0, all others 1 |
| T3 | input scaling differs in form but each is right for its backbone (DenseNet preprocess_input; MobileNetV3 include_preprocessing=True) |

**12 differences, 4 B bugs, 3 traps.**

## UPDATE 2026-12-04: BB1 may be wrong (to confirm by the user)

The notebook also sets every inner non-BN layer `trainable = True` next to the `trianable` typo. Under Keras 3 (TF 2.20) those variables train even when the outer base_model.trainable stays False, so BB1 most likely has no effect on training. See the note at the end of NB2_lung_inception/EXPECTED.md.
