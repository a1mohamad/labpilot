# Answer key: F1_sb3_cleanrl (fresh pair, real, Python)

Written 2026-12-03 by Claude (Opus 5.5) BEFORE any method ran on this pair, by reading both sides. NOT checked by the user.
A (reference): Stable-Baselines3 `95a4016`, folders dqn, ppo, sac, td3, ddpg, common. B (the "user's code"): CleanRL `fe8d8a0`,
the flat folder `cleanrl/` (33 single-file scripts). B's file per algorithm: dqn.py, ppo_continuous_action.py,
sac_continuous_action.py, td3_continuous_action.py, ddpg_continuous_action.py. Defaults only: what a user gets without changing
arguments. Not complete.

## Real differences

| id | algo | difference | A | B |
|---|---|---|---|---|
| Q1 | DQN | learning rate: A 1e-4, B 2.5e-4 | dqn/dqn.py:84 | dqn.py:49 |
| Q2 | DQN | replay buffer: A 1,000,000, B 10,000 | dqn/dqn.py:85 | dqn.py:53 |
| Q3 | DQN | learning starts: A after 100 steps, B after 10,000 | dqn/dqn.py:86 | dqn.py:69 |
| Q4 | DQN | batch size: A 32, B 128 | dqn/dqn.py:87 | dqn.py:61 |
| Q5 | DQN | train frequency: A every 4 steps, B every 10 | dqn/dqn.py:90 | dqn.py:71 |
| Q6 | DQN | target network copy: A every 10,000 steps, B every 500 | dqn/dqn.py:96 | dqn.py:59 |
| Q7 | DQN | exploration fraction: A 0.1 of training, B 0.5 | dqn/dqn.py:97 | dqn.py:67 |
| Q8 | DQN | loss: A Huber (smooth L1), B MSE | dqn/dqn.py:218 | dqn.py:201 |
| Q9 | DQN | gradient clipping: A clips the global norm at 10, B none | dqn/dqn.py:100,227 | (none) |
| Q10 | DQN | network: A [64, 64] ReLU, B 120 then 84 ReLU | dqn/policies.py:50 | dqn.py:95-97 |
| P1 | PPO | value clipping: A off by default (clip_range_vf=None), B on (clip_vloss=True, 0.2) | ppo/ppo.py:91,234 | ppo_continuous_action.py:65,287-295 |
| P2 | PPO | value loss scale: A mse (no 0.5) times vf_coef 0.5; B 0.5 * mse times vf_coef 0.5, so B weighs the value loss half | ppo/ppo.py:244 | ppo_continuous_action.py:295,297 |
| P3 | PPO | learning rate: A constant 3e-4, B anneals linearly to 0 (anneal_lr=True) | ppo/ppo.py:88 | ppo_continuous_action.py:53,202-204 |
| P4 | PPO | B normalizes and clips observations (+-10) and rewards (+-10) with env wrappers; A's algorithm does not (needs VecNormalize) | (none) | ppo_continuous_action.py make_env |
| S1 | SAC | learning rates: A 3e-4 for actor, critic and entropy coef; B critic and entropy 1e-3, actor 3e-4 | sac/sac.py lr | sac_continuous_action.py:57-58 |
| S2 | SAC | learning starts: A 100, B 5,000 | sac/sac.py | sac_continuous_action.py learning_starts |
| S3 | SAC | log std bounds: A clamps to [-20, 2]; B squashes with tanh into [-5, 2] | sac/policies.py:21-22,164 | sac_continuous_action.py:102-103,134-135 |
| S4 | SAC | critic loss: A 0.5 * (mse1 + mse2); B mse1 + mse2 (twice as large) | sac/sac.py:270 | sac_continuous_action.py:266-268 |
| S5 | SAC | actor update: A every step; B every 2 steps (then 2 updates at once) | sac/sac.py | sac_continuous_action.py:59,275 |
| T1 | TD3 | learning rate: A 1e-3, B 3e-4 | td3/td3.py | td3_continuous_action.py learning_rate |
| T2 | TD3 | learning starts: A 100, B 25,000 | td3/td3.py | td3_continuous_action.py learning_starts |
| T3 | TD3 | network: A [400, 300], B [256, 256] | td3/policies.py:145 | td3_continuous_action.py:95,110 |
| T4 | TD3 | exploration noise: A none by default (action_noise=None), B Gaussian 0.1 x action scale | td3/td3.py action_noise | td3_continuous_action.py:63,203 |
| G1 | DDPG | learning rate: A 1e-3, B 3e-4 | ddpg/ddpg.py | ddpg_continuous_action.py learning_rate |
| G2 | DDPG | learning starts: A 100, B 25,000 | ddpg/ddpg.py | ddpg_continuous_action.py learning_starts |
| G3 | DDPG | network: A [400, 300] (from td3 policies), B [256, 256] | td3/policies.py:145 | ddpg_continuous_action.py:86,101 |
| G4 | DDPG | exploration noise: A none by default, B Gaussian 0.1 x action scale | ddpg/ddpg.py action_noise | ddpg_continuous_action.py:59,179 |
| G5 | DDPG | actor update: A every step (policy_delay=1), B every 2 steps (policy_frequency=2) | ddpg/ddpg.py:107 | ddpg_continuous_action.py:219 |

## Traps: the same on both sides (a report must NOT call them different)

| id | algo | same on both sides |
|---|---|---|
| X1 | DQN | gamma 0.99, tau 1.0, final epsilon 0.05, start epsilon 1.0; plain max target (no Double DQN on either side) |
| X2 | DQN | time-limit truncation is not treated as a terminal (A handle_timeout_termination; B stores terminations only, uses final_observation) |
| X3 | PPO | Adam epsilon 1e-5 on both (A common/policies.py:472, B :183) |
| X4 | PPO | minibatch size 64 on both (A batch_size=64; B 2048 / 32 minibatches = 64) |
| X5 | PPO | n_steps 2048, 10 epochs, gamma 0.99, GAE 0.95, clip 0.2, ent 0.0, vf_coef 0.5, max_grad_norm 0.5 |
| X6 | PPO | advantages normalized per minibatch on both; networks 64-64 tanh, separate actor and critic, orthogonal init sqrt(2) and 0.01, log std starts at 0 |
| X7 | SAC | buffer 1e6, batch 256, tau 0.005, gamma 0.99, target entropy -dim(A), auto entropy starting at 1.0, network 256-256 |
| X8 | TD3 | policy delay 2, target policy noise 0.2 clipped at 0.5, critic loss mse1 + mse2 (no 0.5) |
| X9 | TD3/DDPG | tau 0.005, batch 256, buffer 1e6, gamma 0.99, random actions before learning starts |

**28 items, 9 traps.**
