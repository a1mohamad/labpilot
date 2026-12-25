# Answer key: SAC1_sb3_cleanrl (small, library -> script)

Written 2026-12-04 by Claude BEFORE any method ran on this pair, by reading both sides. NOT checked by the user.
A (reference): Stable-Baselines3 SAC - `stable_baselines3/sac/sac.py`, `sac/policies.py`,
`common/off_policy_algorithm.py`, `common/buffers.py` (about 26K tokens). B (the "user's"): CleanRL
`sac_continuous_action.py` (about 3.2K tokens). Consistent with the SAC items S1-S5 of the F1 key.

## Real differences (could change results)

| id | difference | A | B | impact |
|---|---|---|---|---|
| D1 | learning rates: A 3e-4 for actor, critic and entropy coefficient; B critic 1e-3, entropy coefficient 1e-3, actor 3e-4 | sac.py:83 `learning_rate=3e-4`, 194 (ent optimizer uses lr_schedule) | :55 `policy_lr`, :57 `q_lr`, :199-200, :207 | high |
| D2 | learning starts: A after 100 steps; B after 5,000 | sac.py:85 | :53 | high |
| D3 | log std bounds: A clamps a linear output to [-20, 2]; B squashes it with tanh into [-5, 2] | sac/policies.py:21-22, 164 | :102-103, 133-135 | medium |
| D4 | critic loss: A 0.5 * (mse1 + mse2); B mse1 + mse2 (twice as large with the same lr) | sac.py `critic_loss = 0.5 * sum(...)` | :266-268 | medium |
| D5 | actor (and entropy) update: A every gradient step; B every 2 steps, then 2 updates at once (policy_frequency=2) | sac.py train loop, gradient_steps=1 | :59, :275-297 | medium |
| D6 | order inside one step: A updates the entropy coefficient FIRST (with the log-prob of the actions sampled before the critic step), then critic, then actor; B updates critic, then actor, then alpha with a fresh log-prob | sac.py train loop | :264-297 | low |
| D7 | action scale in the log-prob: B subtracts log(action_scale * (1 - tanh^2)) and the critic sees env-scale actions; A works in [-1, 1] (scaled actions in the buffer, correction log(1 - tanh^2)). Same only when the action bounds are [-1, 1] | distributions.py:241, off_policy scale_action | :145-148 | low |

## Bugs in B (B alone)

None known (CleanRL reference script).

## Traps: the same on both sides (a finding here is a false alarm)

| id | same |
|---|---|
| T1 | buffer 1e6; batch 256; tau 0.005; gamma 0.99; target update every step |
| T2 | automatic entropy tuning on both, starting at alpha = 1.0 (A init_value 1.0; B log_alpha = 0); target entropy = -dim(action) |
| T3 | networks 256-256 ReLU for actor and two critics; min of the two target critics in the target |
| T4 | random uniform actions before learning starts |
| T5 | time-limit truncation: both use the real final observation and do not treat truncation as terminal (A handle_timeout_termination + terminal_observation; B real_next_obs + terminations only) |

**7 differences, 0 B bugs, 5 traps.**
