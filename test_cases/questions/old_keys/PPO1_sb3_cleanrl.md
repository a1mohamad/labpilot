# Answer key: PPO1_sb3_cleanrl (small, library -> script)

Written 2026-12-04 by Claude BEFORE any method ran on this pair, by reading both sides. NOT checked by the user.
A (reference): Stable-Baselines3 PPO - `stable_baselines3/ppo/ppo.py`, `common/on_policy_algorithm.py`,
`common/policies.py`, `common/buffers.py` (about 28K tokens). B (the "user's"): CleanRL `ppo_continuous_action.py`
(about 3.7K tokens). Continuous actions (Box), MLP policy. Consistent with the PPO items P1-P4 of the F1 key.

## Real differences (could change results)

| id | difference | A | B | impact |
|---|---|---|---|---|
| D1 | value clipping: A off by default; B on (clip_vloss=True, range = clip_coef 0.2) | ppo.py:91 `clip_range_vf=None`, 234-244 | :67 `clip_vloss: bool = True`, 286-295 | high |
| D2 | value-loss scale: A `F.mse_loss` (no 0.5); B `0.5 * mean(...)`, so with the same vf_coef 0.5 B weighs the value loss half | ppo.py:244, 256 | :295, :297, :300 | medium |
| D3 | learning rate: A constant 3e-4 (float); B anneals linearly to 0 over training (anneal_lr=True) | ppo.py:84 | :53, 202-205 | high |
| D4 | B normalizes observations and rewards with env wrappers and clips both to [-10, 10]; A's algorithm does neither (it needs VecNormalize) | none | make_env :97-100 | high |
| D5 | time-limit truncation: A bootstraps a truncated episode by adding gamma * V(terminal_obs) to the last reward; B treats truncation like termination (`next_done = terminations or truncations`) and does not bootstrap | on_policy_algorithm.py:234-243 | :221, 239-245 | medium |
| D6 | early stop on KL (only when target_kl is set; None by default on both): A checks per minibatch against 1.5 x target_kl and stops before the step; B checks after each epoch against target_kl | ppo.py:267-271 | :307-308 | low |

## Bugs in B (B alone)

None known (CleanRL reference script). Do not count style or logging.

## Traps: the same on both sides (a finding here is a false alarm)

| id | same |
|---|---|
| T1 | lr starts at 3e-4; 2048 steps per rollout; 10 epochs; gamma 0.99; GAE lambda 0.95; clip 0.2; ent_coef 0.0; vf_coef 0.5; max_grad_norm 0.5 |
| T2 | minibatch size 64 on both (A batch_size=64; B 2048 / 32 minibatches = 64) |
| T3 | networks: separate actor and critic MLPs 64-64 with Tanh; orthogonal init sqrt(2), 0.01 for the action head, 1.0 for the value head; state-independent log std starting at 0 |
| T4 | Adam epsilon 1e-5 on both (A policies.py:472; B :183) |
| T5 | advantages normalized per minibatch on both (1e-8) |
| T6 | policy loss: A `-min(adv*r, adv*clip(r))`, B `max(-adv*r, -adv*clip(r))` - the same math |
| T7 | GAE computation is the same (A buffers.py compute_returns_and_advantage; B :237-246) |
| T8 | entropy term: A `+ent_coef * (-mean entropy)`, B `-ent_coef * mean entropy` - the same |
| T9 | actions clipped to the bounds before env.step on both (A np.clip :216; B ClipAction wrapper :96) |

**6 differences, 0 B bugs, 9 traps.**
