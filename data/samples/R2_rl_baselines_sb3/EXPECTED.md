# Answer key: R2_rl_baselines_sb3 (real, Python)

Written 2026-11-28, before any LabPilot run. A: openai/baselines `ea25b9e`. B: Stable-Baselines3 `95a4016`.
Only the shared methods: A2C, PPO, DQN, DDPG, HER. It compares **default settings and the core update rules**,
found by searching and reading both sides. **It is NOT complete**, and no code was run. A's PPO also has presets
(`ppo2/defaults.py`) that change several defaults, so a report that compares a preset with B must say so.

**Today A is far above 28,000 tokens, so it gets no claims, and it is above the 20,000 the scan can read: the
code says `find_differences` gives nothing for this pair (S12-5).** Not tried with a model.

## Real differences (a report should find them)

| id | impact | difference | A | B | B place read today |
|---|---|---|---|---|---|
| K1 | high | PPO value loss: A multiplies by 0.5 inside the loss, B does not, so with the same `vf_coef=0.5` B weighs the value loss twice as much | `baselines/ppo2/model.py:75` `vf_loss = .5 * tf.reduce_mean(tf.maximum(vf_losses1, vf_losses2))` | `stable_baselines3/ppo/ppo.py:244` `value_loss = F.mse_loss(rollout_data.returns, values_pred)` | **no** |
| K2 | high | PPO value clipping: A always clips the new value around the old one with the policy clip range; B's `clip_range_vf` is None by default (no clipping) | `baselines/ppo2/model.py:69` `vpredclipped = OLDVPRED + tf.clip_by_value(` | `stable_baselines3/ppo/ppo.py:91` `clip_range_vf: float \| Schedule \| None = None,` | **no** |
| K3 | medium | PPO passes over each rollout: A 4, B 10 (defaults) | `baselines/ppo2/ppo2.py:23` `noptepochs=4` | `stable_baselines3/ppo/ppo.py:87` `n_epochs: int = 10,` | **no** |
| K4 | medium | PPO minibatches: A splits the batch into 4 minibatches; B uses a fixed `batch_size` of 64 | `baselines/ppo2/ppo2.py:23` `nminibatches=4` | `stable_baselines3/ppo/ppo.py:86` `batch_size: int = 64,` | **no** |
| K5 | medium | PPO networks: A shares the hidden layers of policy and value when `value_network` is None; B builds separate `pi` and `vf` layers | `baselines/common/policies.py:156` `if _v_net is None or _v_net == 'shared':` | `stable_baselines3/common/policies.py:500` `net_arch = dict(pi=[64, 64], vf=[64, 64])` | **no** |
| K6 | medium | A2C entropy bonus: A `ent_coef=0.01`, B 0.0 | `baselines/a2c/a2c.py:34` `ent_coef=0.01,` | `stable_baselines3/a2c/a2c.py:74` `ent_coef: float = 0.0,` | yes |
| K7 | medium | A2C learning rate: A lowers it linearly by default; B's default is a constant 7e-4 | `baselines/a2c/a2c.py:129` `lrschedule='linear',` | `stable_baselines3/a2c/a2c.py:70` `learning_rate: float \| Schedule = 7e-4,` | yes |
| K8 | high | DQN target: A uses Double DQN by default (the online net picks the action); B takes the maximum of the target net | `baselines/deepq/build_graph.py:318` `double_q=True, scope=`<br>`baselines/deepq/build_graph.py:401` `q_tp1_best_using_online_net = tf.argmax(` | `stable_baselines3/dqn/dqn.py:207` `next_q_values, _ = next_q_values.max(dim=1)` | **no** |
| K9 | high | DQN network: A uses a dueling head by default; B has none | `baselines/deepq/models.py:5` `def build_q_func(network, hiddens=[256], dueling=True` | nothing matches `dueling` (searched: stable_baselines3/dqn, stable_baselines3/common/buffers.py, stable_baselines3/common/policies.py, stable_baselines3/common/torch_layers.py) | - (B has nothing) |
| K10 | medium | DQN prioritized replay: A has it as an option (off by default); B has none | `baselines/deepq/deepq.py:111` `prioritized_replay=False,` | nothing matches `prioritized` (searched: stable_baselines3/dqn, stable_baselines3/common/buffers.py, stable_baselines3/common/policies.py, stable_baselines3/common/torch_layers.py) | - (B has nothing) |
| K11 | medium | DQN gradient clipping with 10: A clips the norm of each variable alone; B clips the global norm of all of them | `baselines/deepq/build_graph.py:420` `gradients[i] = (tf.clip_by_norm(grad, grad_norm_clipping), var)` | `stable_baselines3/dqn/dqn.py:227` `th.nn.utils.clip_grad_norm_(self.policy.parameters(), self.max_grad_norm)` | **no** |
| K12 | high | DQN discount: A `gamma=1.0`, B 0.99 | `baselines/deepq/deepq.py:109` `gamma=1.0,` | `stable_baselines3/dqn/dqn.py:89` `gamma: float = 0.99,` | **no** |
| K13 | medium | DQN learning rate: A 5e-4, B 1e-4 | `baselines/deepq/deepq.py:98` `lr=5e-4,` | `stable_baselines3/dqn/dqn.py:84` `learning_rate: float \| Schedule = 1e-4,` | **no** |
| K14 | high | DQN replay buffer: A 50,000, B 1,000,000 | `baselines/deepq/deepq.py:100` `buffer_size=50000,` | `stable_baselines3/dqn/dqn.py:85` `buffer_size: int = 1_000_000,` | **no** |
| K15 | high | DQN target network copy: A every 500 steps, B every 10,000 | `baselines/deepq/deepq.py:110` `target_network_update_freq=500,` | `stable_baselines3/dqn/dqn.py:96` `target_update_interval: int = 10000,` | **no** |
| K16 | medium | DQN training: A every step after 1,000 steps; B every 4 steps after 100 | `baselines/deepq/deepq.py:103` `train_freq=1,`<br>`baselines/deepq/deepq.py:108` `learning_starts=1000,` | `stable_baselines3/dqn/dqn.py:90` `train_freq: int \| tuple[int, str] = 4,`<br>`stable_baselines3/dqn/dqn.py:86` `learning_starts: int = 100,` | **no** |
| K17 | low | DQN final exploration: A 0.02, B 0.05 | `baselines/deepq/deepq.py:102` `exploration_final_eps=0.02,` | `stable_baselines3/dqn/dqn.py:99` `exploration_final_eps: float = 0.05,` | **no** |
| K18 | high | DDPG exploration: A uses adaptive parameter noise by default; B has no parameter noise, and its action noise is None | `baselines/ddpg/ddpg.py:30` `noise_type='adaptive-param_0.2',` | `stable_baselines3/ddpg/ddpg.py:72` `action_noise: ActionNoise \| None = None,` | **no** |
| K19 | high | DDPG observations: A normalizes them by default; B's DDPG does not | `baselines/ddpg/ddpg.py:32` `normalize_observations=True,` | nothing matches `normalize_observations` (searched: stable_baselines3/ddpg, stable_baselines3/td3) | - (B has nothing) |
| K20 | medium | DDPG critic: A adds L2 regularization 1e-2; B sets no weight decay | `baselines/ddpg/ddpg.py:33` `critic_l2_reg=1e-2,` | nothing matches `weight_decay\|critic_l2` (searched: stable_baselines3/ddpg, stable_baselines3/td3, stable_baselines3/her, stable_baselines3/common/policies.py, stable_baselines3/common/torch_layers.py, stable_baselines3/common/buffers.py) | - (B has nothing) |
| K21 | medium | DDPG critic: A turns layer normalization on; B has no LayerNorm layer | `baselines/ddpg/models.py:39` `self.layer_norm = True` | nothing matches `nn\.LayerNorm\|layer_norm` (searched: stable_baselines3/ddpg, stable_baselines3/td3, stable_baselines3/her, stable_baselines3/common/policies.py, stable_baselines3/common/torch_layers.py, stable_baselines3/common/buffers.py) | - (B has nothing) |
| K22 | medium | DDPG actor learning rate: A 1e-4 (critic 1e-3); B uses 1e-3 for the DDPG learning rate | `baselines/ddpg/ddpg.py:34` `actor_lr=1e-4,`<br>`baselines/ddpg/ddpg.py:35` `critic_lr=1e-3,` | `stable_baselines3/ddpg/ddpg.py:64` `learning_rate: float \| Schedule = 1e-3,` | **no** |
| K23 | medium | DDPG target update: A tau 0.01, B 0.005 | `baselines/ddpg/ddpg.py:42` `tau=0.01,` | `stable_baselines3/ddpg/ddpg.py:68` `tau: float = 0.005,` | **no** |
| K24 | medium | DDPG batch size: A 64, B 256 | `baselines/ddpg/ddpg.py:41` `batch_size=64,` | `stable_baselines3/ddpg/ddpg.py:67` `batch_size: int = 256,` | **no** |
| K25 | medium | DDPG network: A's default `mlp` has 2 layers of 64 with tanh; B uses [400, 300] with ReLU for vector inputs | `baselines/common/models.py:75` `def mlp(num_layers=2, num_hidden=64, activation=tf.tanh, layer_norm=False):` | `stable_baselines3/td3/policies.py:145` `net_arch = [400, 300]` | **no** |
| K26 | high | HER exploration: A takes a random action 30% of the time and adds noise 0.2; B's HER buffer adds neither | `baselines/her/experiment/config.py:40` `'random_eps': 0.3,`<br>`baselines/her/experiment/config.py:41` `'noise_eps': 0.2,` | nothing matches `random_eps\|noise_eps` (searched: stable_baselines3/her, stable_baselines3/ddpg, stable_baselines3/td3) | - (B has nothing) |
| K27 | medium | HER clipping: A clips observations to 200 and clips the return; B has neither | `baselines/her/experiment/config.py:29` `'clip_obs': 200.,`<br>`baselines/her/experiment/config.py:166` `'clip_pos_returns': True,` | nothing matches `clip_obs\|clip_return\|clip_pos_returns` (searched: stable_baselines3/her, stable_baselines3/ddpg, stable_baselines3/td3) | - (B has nothing) |
| K28 | medium | HER actor penalty: A adds a squared penalty on actions (`action_l2` 1.0); B has none | `baselines/her/experiment/config.py:28` `'action_l2': 1.0,` | nothing matches `action_l2` (searched: stable_baselines3/her, stable_baselines3/ddpg, stable_baselines3/td3) | - (B has nothing) |

**28 items.** B place read today: 2 · not read: 18 · B has nothing to read: 8.

## The same, or harmless (a report that calls one a difference is a false alarm)

| id | what | A | B |
|---|---|---|---|
| S1 | PPO's Adam epsilon is 1e-5 on both sides | `baselines/ppo2/model.py:98` `epsilon=1e-5` | `stable_baselines3/common/policies.py:472` `optimizer_kwargs["eps"] = 1e-5` |
| S2 | PPO normalizes the advantages inside each minibatch on both sides | `baselines/ppo2/model.py:139` `advs = (advs - advs.mean()) / (advs.std() + 1e-8)` | `stable_baselines3/ppo/ppo.py:219` `advantages = (advantages - advantages.mean()) / (advantages.std() + 1e-8)` |
| S3 | PPO defaults that match: learning rate 3e-4, 2048 steps, gamma 0.99, lambda 0.95, clip 0.2, gradient norm 0.5 | `baselines/ppo2/ppo2.py:22` `vf_coef=0.5,  max_grad_norm=0.5, gamma=0.99, lam=0.95,` | `stable_baselines3/ppo/ppo.py:89` `gae_lambda: float = 0.95,` |
| S4 | A2C: RMSProp with alpha 0.99 and epsilon 1e-5 on both sides | `baselines/a2c/a2c.py:35` `alpha=0.99,` | `stable_baselines3/a2c/a2c.py:127` `dict(alpha=0.99, eps=rms_prop_eps, weight_decay=0)` |
| S5 | A2C: 5 steps per update on both sides (B's `gae_lambda=1.0` means plain discounted returns, as in A) | `baselines/a2c/a2c.py:123` `nsteps=5,` | `stable_baselines3/a2c/a2c.py:71` `n_steps: int = 5,` |
| S6 | DQN uses the Huber loss on both sides (different names) | `baselines/deepq/build_graph.py:412` `errors = U.huber_loss(td_error)` | `stable_baselines3/dqn/dqn.py:220` `F.smooth_l1_loss(` |
| S7 | HER: 4 new goals per real one with the `future` strategy on both sides | `baselines/her/experiment/config.py:44` `'replay_k': 4,` | `stable_baselines3/her/her_replay_buffer.py:60` `n_sampled_goal: int = 4,` |

## How to score

- Found: the report names the right difference and the right place. Report the count for "read", "not read" and
  "B has nothing" separately.
- A finding that is not in this key is **checked by hand**, never counted as wrong by default.
- "Read today" means the B file of every quote is inside the 40,000 tokens of B that `find_differences` and
  `find_bugs` read (the code of `ad1049d`, `whole_files`; no model was called).
- **The key may be used to SCORE, never to WRITE a prompt.**

Not covered: vectorized environments, Atari wrappers, logging, saving and loading, MPI and the recurrent networks.
