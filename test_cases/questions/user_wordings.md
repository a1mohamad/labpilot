# Vague -> clear question set v2 (2026-12-14)

## S1_dqn

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | no subject | Why is it not the same as the reference? |
| v1 | pair | bugs / correct? | pointing word | Is this part correct? |
| v2 | pair | explain | only a number | The reference reaches 500 on CartPole and mine stops near 180. How does the reference get there? |
| v3 | pair | locate | only a behaviour | My agent forgets what it learned after a while. Where in my code could that come from? |
| v4 | pair | next step | user's words | What should I change next in the part that picks random moves? |
| v5 | pair | settings | everything | Tell me every setting that matters. |
| v6 | B | bugs / correct? | very short | bugs? |
| v7 | B | explain | weak English | pls explain how my code train, i not understand all |
| v8 | B | next step | mixed wishes | Is my code good, how can I make it learn faster, and what should I try next? |
| v9 | A | explain | word fits several | How is the network updated here? |
| v10 | A | settings | wrong premise / unknown name | Why is the default learning rate of this DQN 0.01? |
| c_broad0 | pair | why results differ | clear | My DQN (B) learns more slowly and reaches lower returns on CartPole than the reference DQN (A). Which settings or update steps differ? |
| c_narrow | pair | settings | clear | Does B use the same discount factor (gamma) as A's DQN? |
| c_b | B | explain | clear | In my DQN script, how often is the target network updated, and with which tau? |
| c_a | A | settings | clear | What is the default exploration schedule (initial epsilon, final epsilon, fraction) of this DQN? |
| f1 | pair | - | follow-up: ellipsis | And the exploration settings? (after c_broad0) |
| f2 | pair | - | follow-up: what else | What else could make it worse? (after v0) |

## PPO1_sb3_cleanrl

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | pointing word | Why does mine do that and the reference does not? |
| v1 | pair | bugs / correct? | only a number | My PPO gets about 1,500 and the reference gets about 2,500. Is there a bug in mine? |
| v2 | pair | explain | only a behaviour | My policy becomes very random late in training. How does the reference keep it stable? |
| v3 | pair | locate | user's words | Where do the two codes stop the policy from changing too much in one update? |
| v4 | pair | next step | everything | Go through everything and tell me what to change first. |
| v5 | pair | settings | very short | settings? |
| v6 | B | bugs / correct? | weak English | my ppo code have mistake? reward not go up good |
| v7 | B | explain | mixed wishes | Explain my code, and also is the advantage right, and why is it slow? |
| v8 | B | next step | word fits several | What should I change in the loss next? |
| v9 | A | explain | wrong premise / unknown name | How does this PPO use its replay buffer of old episodes? |
| v10 | A | settings | no subject | Which ones matter most? |
| c_broad0 | pair | why results differ | clear | My PPO (B) gets lower returns on a continuous-control MuJoCo task than the reference PPO (A). Which settings or loss terms differ? |
| c_narrow | pair | settings | clear | Is B's PPO clip range the same as A's default? |
| c_b | B | explain | clear | In my PPO script, how is the advantage normalized and is the value loss clipped? |
| c_a | A | settings | clear | What are the default n_steps, batch_size and n_epochs of this PPO? |
| f1 | pair | - | follow-up: points into the answer | The second point: where is it in my code? (after c_broad0) |
| f2 | pair | - | follow-up: new topic | Separate question: how are the observations normalized in my code? (after v0) |

## SAC1_sb3_cleanrl

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | only a number | Mine reaches about 4,000 and the reference about 5,500. Why? |
| v1 | pair | bugs / correct? | only a behaviour | My Q values grow bigger and bigger. Is something wrong? |
| v2 | pair | explain | user's words | How do the two codes handle the bonus for acting randomly? |
| v3 | pair | locate | everything | Show me where everything important is in both codes. |
| v4 | pair | next step | very short | what next? |
| v5 | pair | settings | weak English | which number in sac i must check, mine work not like reference |
| v6 | B | bugs / correct? | mixed wishes | Find the bugs in my code, explain the critic part, and tell me if the speed is fine. |
| v7 | B | explain | word fits several | How is the target computed? |
| v8 | B | next step | wrong premise / unknown name | My SAC uses only one Q network. What should I try next? |
| v9 | A | explain | no subject | How does it work? |
| v10 | A | settings | pointing word | What is the default value of that one? |
| c_broad0 | pair | why results differ | clear | My SAC (B) gets lower returns on a MuJoCo task than the reference SAC (A). Which settings or update rules differ? |
| c_narrow | pair | settings | clear | Does B update the target networks with the same tau as A? |
| c_b | B | explain | clear | In my SAC script, how is the entropy coefficient (alpha) tuned? |
| c_a | A | settings | clear | What are the default learning_starts and train_freq of this SAC? |
| f1 | pair | - | follow-up: what else | Anything else? (after c_broad0) |
| f2 | pair | - | follow-up: pronoun | Why does it matter so much? (after v0) |

## NB2_lung_inception

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | only a behaviour | My validation curve jumps up and down but the reference is smooth. Why? |
| v1 | pair | bugs / correct? | user's words | Is the part that makes the pictures ready for the model right in mine? |
| v2 | pair | explain | everything | Explain both notebooks completely. |
| v3 | pair | locate | very short | where augmentation? |
| v4 | pair | next step | weak English | what i should try next for better auc, my notebook less than reference |
| v5 | pair | settings | mixed wishes | Which settings differ, which are important, and can you fix mine? |
| v6 | B | bugs / correct? | word fits several | Is the model set up correctly? |
| v7 | B | explain | wrong premise / unknown name | How does my notebook use the DenseNet backbone? |
| v8 | B | next step | no subject | What now? |
| v9 | A | explain | pointing word | What does this cell do? |
| v10 | A | settings | only a number | This notebook gets 0.84 AUC. Which settings give that? |
| c_broad0 | pair | why results differ | clear | My lung X-ray classifier notebook (B) gets a lower validation AUC than the reference notebook (A). Which preprocessing, training or model settings differ? |
| c_narrow | pair | settings | clear | Do A and B resize the X-ray images to the same size? |
| c_b | B | explain | clear | In my notebook, which layers of InceptionV3 are trainable during fine-tuning? |
| c_a | A | settings | clear | What image size and batch size does this notebook use? |
| f1 | pair | - | follow-up: new topic | Different thing: which optimizer does my notebook use? (after c_broad0) |
| f2 | pair | - | follow-up: ellipsis | And the class weights? (after v0) |

## S3_quora

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | user's words | Why does my code find fewer real duplicate pairs than the paper's method? |
| v1 | pair | bugs / correct? | everything | Check my whole code against the paper for anything wrong. |
| v2 | pair | explain | very short | paper model? |
| v3 | pair | locate | weak English | where in my code is the part like the paper, the same question thing? |
| v4 | pair | next step | mixed wishes | Tell me what to try next, and also why my F1 is low, and is my code clean? |
| v5 | pair | settings | word fits several | Is the size the same as in the paper? |
| v6 | B | bugs / correct? | wrong premise / unknown name | My code uses the paper's attention layer. Is it implemented right? |
| v7 | B | explain | no subject | Explain it. |
| v8 | B | next step | pointing word | Should I change that part? |
| v9 | A | explain | only a number | The paper reports 0.88 F1. How does its method reach it? |
| v10 | A | settings | only a behaviour | Which settings in the paper stop the model from overfitting? |
| c_broad0 | pair | why results differ | clear | My duplicate-question classifier (B) gets a lower F1 than the paper (A) reports. Which model parts, training settings or evaluation steps differ from the paper? |
| c_narrow | pair | settings | clear | Does B use the same embedding size as the paper describes? |
| c_b | B | explain | clear | In B_train.py, how is the classification threshold chosen for the F1 score? |
| c_a | A | settings | clear | Which loss function and optimizer does the paper use? |
| f1 | pair | - | follow-up: pronoun | Is it the main reason? (after c_broad0) |
| f2 | pair | - | follow-up: points into the answer | Explain the first point more. (after v0) |

## ADAM1_paper_torch

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | everything | Compare everything and tell me all the reasons my training differs. |
| v1 | pair | bugs / correct? | very short | correct? |
| v2 | pair | explain | weak English | how my adam work vs the paper, i dont get the update |
| v3 | pair | locate | mixed wishes | Where is the step size computed, is it the same as the paper, and is it fast? |
| v4 | pair | next step | word fits several | What should I change in the average next? |
| v5 | pair | settings | wrong premise / unknown name | Why does my Adam use a default beta2 of 0.9 like the paper? |
| v6 | B | bugs / correct? | no subject | Anything wrong? |
| v7 | B | explain | pointing word | What does this line do? |
| v8 | B | next step | only a number | With my optimizer the loss stops at 0.45. What should I try next? |
| v9 | A | explain | only a behaviour | The paper says the first steps behave well. How does the method do that? |
| v10 | A | settings | user's words | Which numbers control how much the past gradients matter? |
| c_broad0 | pair | why results differ | clear | My Adam optimizer (B) trains worse than the method described in the paper (A). Which update rules or settings differ? |
| c_narrow | pair | settings | clear | Does B use the same default epsilon as the paper? |
| c_b | B | explain | clear | In adam.py, how is the bias correction of the first and second moments computed? |
| c_a | A | settings | clear | What default values of alpha, beta1, beta2 and epsilon does the paper give? |
| f1 | pair | - | follow-up: ellipsis | And the weight decay? (after c_broad0) |
| f2 | pair | - | follow-up: what else | What else? (after v0) |

## OTP1_rfc_go

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | very short | codes differ why |
| v1 | pair | bugs / correct? | weak English | my otp is have bug? some code not accept by phone app |
| v2 | pair | explain | mixed wishes | Explain how codes are made in both, which one is right, and is mine secure? |
| v3 | pair | locate | word fits several | Where is the counter handled? |
| v4 | pair | next step | wrong premise / unknown name | My library uses SHA-256 by default, like the standard says. What should I test next? |
| v5 | pair | settings | no subject | What are the defaults? |
| v6 | B | bugs / correct? | pointing word | Is that check right? |
| v7 | B | explain | only a number | About 1 in 10 of my codes fail. How does my code make them? |
| v8 | B | next step | only a behaviour | Codes made near the end of a time window often fail. What should I change? |
| v9 | A | explain | user's words | How does the standard turn the long number into the short code? |
| v10 | A | settings | everything | List every setting the standard allows. |
| c_broad0 | pair | why results differ | clear | The one-time passwords from my library (B) do not match the standard (A), or valid codes are rejected. Which steps or settings differ? |
| c_narrow | pair | settings | clear | Does B use the same default time step (period) as the standard? |
| c_b | B | explain | clear | In my library, how does validation handle clock skew (the allowed time window)? |
| c_a | A | settings | clear | How does the standard compute the dynamic truncation of the HMAC result? |
| f1 | pair | - | follow-up: points into the answer | The last one: how do I fix it? (after c_broad0) |
| f2 | pair | - | follow-up: new topic | New question: does my library support 8-digit codes? (after v0) |

## R1_go_toml

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | weak English | my toml decode differ from reference, why it happen |
| v1 | pair | bugs / correct? | mixed wishes | Is my decoder wrong, how do I fix it, and why are the errors different? |
| v2 | pair | explain | word fits several | How is the value converted? |
| v3 | pair | locate | wrong premise / unknown name | Where does B keep its regular expression for keys? |
| v4 | pair | next step | no subject | What should I do? |
| v5 | pair | settings | pointing word | Is that option on by default? |
| v6 | B | bugs / correct? | only a number | 12 of my 200 files fail. Is there a bug? |
| v7 | B | explain | only a behaviour | My program gets slow on big files. How does my decoder read the text? |
| v8 | B | next step | user's words | What should I change in the part that cuts the text into pieces? |
| v9 | A | explain | everything | Explain the whole library. |
| v10 | A | settings | very short | options? |
| c_broad0 | pair | why results differ | clear | With B, my TOML config files decode differently, or give errors, compared with the reference library A. Why? |
| c_narrow | pair | settings | clear | Do A and B treat a duplicate key in a table the same way? |
| c_b | B | explain | clear | In B, how are local dates without a time zone decoded? |
| c_a | A | settings | clear | How does A report an error for a duplicate key, and with which message? |
| f1 | pair | - | follow-up: what else | More differences? (after c_broad0) |
| f2 | pair | - | follow-up: pronoun | Is it a bug or a choice? (after v0) |

## R3_jsonschema

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | mixed wishes | Why do the results differ, which one is right, and how do I fix mine? |
| v1 | pair | bugs / correct? | word fits several | Is the check right? |
| v2 | pair | explain | wrong premise / unknown name | How does B download remote schemas by default? |
| v3 | pair | locate | no subject | Where is it? |
| v4 | pair | next step | pointing word | Should I keep this behaviour? |
| v5 | pair | settings | only a number | 15 of my 300 documents get a different result. Which settings could cause that? |
| v6 | B | bugs / correct? | only a behaviour | Some valid documents are rejected. Is there a bug? |
| v7 | B | explain | user's words | How does my code build the fast checking function? |
| v8 | B | next step | everything | Review all my code and tell me what to improve. |
| v9 | A | explain | very short | how validate? |
| v10 | A | settings | weak English | which option i need for check email and date |
| c_broad0 | pair | why results differ | clear | B accepts or rejects different JSON documents than the reference validator A. Why? |
| c_narrow | pair | settings | clear | Do A and B check the 'format' keyword the same way by default? |
| c_b | B | explain | clear | In B, how is the 'pattern' keyword compiled and checked? |
| c_a | A | settings | clear | Which JSON Schema drafts does A support, and how does it choose one? |
| f1 | pair | - | follow-up: new topic | Another thing: is B faster than A? (after c_broad0) |
| f2 | pair | - | follow-up: ellipsis | And for $ref? (after v0) |

## R2_rl_baselines_sb3

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | word fits several | Why does the update differ? |
| v1 | pair | bugs / correct? | wrong premise / unknown name | Is the bug in my A2C's replay buffer? |
| v2 | pair | explain | no subject | Explain. |
| v3 | pair | locate | pointing word | Where is that in mine? |
| v4 | pair | next step | only a number | My agents score about 30% lower. What should I try first? |
| v5 | pair | settings | only a behaviour | Training is unstable on my side. Which settings should I look at? |
| v6 | B | bugs / correct? | user's words | Is the part that remembers old steps correct? |
| v7 | B | explain | everything | Explain every algorithm in my code. |
| v8 | B | next step | very short | improve? |
| v9 | A | explain | weak English | how this baselines code make the advantage, i read but not understand |
| v10 | A | settings | mixed wishes | List the defaults of every algorithm, say which matter, and compare them with the papers. |
| c_broad0 | pair | why results differ | clear | My DQN gets lower scores than the reference DQN on the same task. Why? |
| c_broad1 | pair | why results differ | clear | My PPO gets lower scores than the reference PPO on the same task. Why? |
| c_narrow | pair | settings | clear | Is the default replay buffer size of B's DQN the same as A's? |
| c_b | B | explain | clear | In B's PPO, how is the clip range applied to the value function? |
| c_a | A | settings | clear | What is the default exploration fraction of A's DQN (deepq)? |
| f1 | pair | - | follow-up: pronoun | Why do they do that? (after c_broad0) |
| f2 | pair | - | follow-up: points into the answer | The third one: which side is right? (after v0) |

## F1_sb3_cleanrl

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | wrong premise / unknown name | Why is my PPO worse even though both use the same learning rate? |
| v1 | pair | bugs / correct? | no subject | Is it wrong? |
| v2 | pair | explain | pointing word | How does that one work? |
| v3 | pair | locate | only a number | My DQN gets half of the reference return. Where should I look? |
| v4 | pair | next step | only a behaviour | My agents learn and then forget. What should I try next? |
| v5 | pair | settings | user's words | Which numbers decide how often the copy of the network is refreshed? |
| v6 | B | bugs / correct? | everything | Check every file in my code for bugs. |
| v7 | B | explain | very short | explain ddpg? |
| v8 | B | next step | weak English | what next i try, my agent all bad |
| v9 | A | explain | mixed wishes | Explain how the algorithms share code, which one is the simplest, and where to start. |
| v10 | A | settings | word fits several | What is the default size? |
| c_broad0 | pair | why results differ | clear | My DQN on CartPole learns worse than the reference DQN. Why? |
| c_broad1 | pair | why results differ | clear | My PPO on a continuous-control MuJoCo task gets lower returns than the reference PPO. Why? |
| c_narrow | pair | settings | clear | Is the learning rate of B's PPO the same as A's? |
| c_b | B | explain | clear | In B's dqn.py, how often is the target network copied? |
| c_a | A | settings | clear | What are the default gamma and gae_lambda of A's PPO? |
| f1 | pair | - | follow-up: ellipsis | And the PPO part? (after c_broad0) |
| f2 | pair | - | follow-up: what else | What else could make them worse? (after v0) |

## SM1_mingpt_nanogpt

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | no subject | Why is it not the same as the reference? |
| v1 | pair | bugs / correct? | pointing word | Is this part correct? |
| v2 | pair | explain | only a number | The reference reaches 3.1 validation loss and mine 3.4. How does the reference train? |
| v3 | pair | locate | only a behaviour | My loss jumps up suddenly in the middle of training. Where could that come from? |
| v4 | pair | next step | user's words | What should I change next in the part that decides which earlier words the model looks at? |
| v5 | pair | settings | everything | Tell me every setting that matters. |
| v6 | B | bugs / correct? | very short | bugs? |
| v7 | B | explain | weak English | pls explain how my model make the next word |
| v8 | B | next step | mixed wishes | Is my training good, how can I make it faster, and what should I try next? |
| v9 | A | explain | word fits several | How is the layer built? |
| v10 | A | settings | wrong premise / unknown name | Why does this GPT use no dropout by default? |
| c_broad0 | pair | why results differ | clear | My GPT model and training script (B) reach a higher validation loss than the reference GPT code (A). Which model or training settings differ? |
| c_narrow | pair | settings | clear | Do A and B use the same dropout values? |
| c_b | B | explain | clear | In B's model.py, how is the causal mask applied to the attention weights? |
| c_a | A | settings | clear | What weight decay does A apply, and to which parameters? |
| f1 | pair | - | follow-up: points into the answer | The first one: where is it in my code? (after c_broad0) |
| f2 | pair | - | follow-up: new topic | Separate question: how does my script save checkpoints? (after v0) |

## PA1_lora_paper

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | pointing word | Why does mine do that and the paper does not? |
| v1 | pair | bugs / correct? | only a number | My score is 2 points lower than the paper reports. Is there a bug in mine? |
| v2 | pair | explain | only a behaviour | My fine-tuned model forgets the old task. How does the paper's method avoid that? |
| v3 | pair | locate | user's words | Where do the two add the small extra matrices? |
| v4 | pair | next step | everything | Go through everything and tell me what to change first. |
| v5 | pair | settings | very short | settings? |
| v6 | B | bugs / correct? | weak English | my lora code have mistake? result not good |
| v7 | B | explain | mixed wishes | Explain my code, and also is the merge right, and why is the memory high? |
| v8 | B | next step | word fits several | What should I change in the layer next? |
| v9 | A | explain | wrong premise / unknown name | How does the paper train the full weight matrix together with LoRA? |
| v10 | A | settings | no subject | Which ones matter most? |
| c_broad0 | pair | why results differ | clear | My LoRA fine-tuning code (B) gives worse results than the method described in the paper (A). Which parts of the method or which settings differ? |
| c_narrow | pair | settings | clear | Does B scale the LoRA update with the same factor (alpha / r) as the paper? |
| c_b | B | explain | clear | In loralib, how is the LoRA weight merged into the frozen weight for inference? |
| c_a | A | settings | clear | Which rank r and scaling alpha does the paper use for GPT-3? |
| f1 | pair | - | follow-up: what else | Anything else? (after c_broad0) |
| f2 | pair | - | follow-up: pronoun | Does it change the result much? (after v0) |

## BG1_torchvision_timm

| id | side | intent | kind | question |
|---|---|---|---|---|
| v0 | pair | why results differ | only a number | My ResNet-50 gets 74.2% top-1 and the reference recipe gets 76.1%. Why? |
| v1 | pair | bugs / correct? | only a behaviour | My training loss goes down but validation accuracy stops early. Is something broken? |
| v2 | pair | explain | user's words | How do the two codes make the pictures look different every time? |
| v3 | pair | locate | everything | Show me where everything important is in both codes. |
| v4 | pair | next step | very short | what next? |
| v5 | pair | settings | weak English | which number in training i must check, mine not like reference |
| v6 | B | bugs / correct? | mixed wishes | Find the bugs in my training script, explain the scheduler, and tell me if the speed is fine. |
| v7 | B | explain | word fits several | How does the norm work? |
| v8 | B | next step | wrong premise / unknown name | My script uses SGD like the reference. What should I try next? |
| v9 | A | explain | no subject | How does it work? |
| v10 | A | settings | pointing word | What is the default value of that one? |
| c_broad0 | pair | why results differ | clear | My ResNet-50 trained with B gets lower ImageNet accuracy than the reference ResNet-50 recipe (A). Which model or training settings differ? |
| c_narrow | pair | settings | clear | Do A and B use the same label smoothing value? |
| c_b | B | explain | clear | In B's train.py, which learning-rate scheduler is the default, and what warmup does it use? |
| c_a | A | settings | clear | What label smoothing and mixup values does A's reference recipe use for ResNet-50? |
| f1 | pair | - | follow-up: new topic | Different thing: how many epochs does my script train by default? (after c_broad0) |
| f2 | pair | - | follow-up: ellipsis | And the weight decay? (after v0) |

## CHAT (no file)

| id | side | intent | kind | question |
|---|---|---|---|---|
| chat0 | chat | - | no subject | Why does it happen? |
| chat1 | chat | - | pointing word | Is this right? |
| chat2 | chat | - | only a number | My accuracy is 62% and the tutorial says 90%. Why? |
| chat3 | chat | - | only a behaviour | My loss becomes nan after some steps. |
| chat4 | chat | - | user's words | How do I stop my model from learning the training pictures by heart? |
| chat5 | chat | - | everything | Tell me everything about training neural networks well. |
| chat6 | chat | - | very short | lr? |
| chat7 | chat | - | weak English | why my gan train not stable, images all same |
| chat8 | chat | - | mixed wishes | Explain transformers, fix my overfitting, and suggest a GPU. |
| chat9 | chat | - | word fits several | Which norm should I use? |
| chat10 | chat | - | wrong premise / unknown name | Why does Adam not need a learning rate? |
| chat11 | chat | - | follow-up: ellipsis | And for a CNN? (with history) |
| chat12 | chat | - | follow-up: points into the answer | How do I check the second one? (with history) |
| chat13 | chat | - | follow-up: what else | What else? (with history) |
| chat14 | chat | - | follow-up: new topic | Separate question: how do I save a PyTorch model? (with history) |
| chat15 | chat | - | follow-up: pronoun | Why does it help? (with history) |
