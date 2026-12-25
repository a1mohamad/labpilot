# Spam filter (reference)

A multinomial naive Bayes classifier for short messages.

## Results

Data: 4,457 training messages and 1,115 test messages (the split of `split.json`, seed 42).

| metric | value |
|---|---|
| test accuracy | 0.9839 |
| test F1 (spam) | 0.9391 |

Mean of 5 seeds of the split; the spread between seeds is 0.003.
