# Answer key: S1_dqn (small, library -> script)

Copied on 2026-12-04 from the DQN items Q1-Q10 of `harness/second_look/F1_EXPECTED.md` (written 2026-12-03 before any method ran). A = SB3 DQN files, B = CleanRL `dqn.py`.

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

Traps: X1 and X2 of F1_EXPECTED.md (gamma, tau, epsilon values, no Double DQN on either side; truncation handling).
