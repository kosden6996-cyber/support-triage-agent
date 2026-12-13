# Which model should read your support inbox?

Every company that wants AI in customer support asks the same three things: **which model, what will it cost, and where will it let us down?** Most answers are opinions. This is a measured one.

**Results page:** https://kosden6996-cyber.github.io/support-triage-agent/

## The answer in three lines

1. **Your past tickets matter more than the model you pick.** Show a model 8 similar past messages and it gets 10 to 20 points more accurate. That held for every model tested both ways. Claude Haiku 5.5 with examples beat the larger Claude Sonnet 5.5 without them.
2. **You do not need the expensive model for everything.** Let a small model handle the messages it is sure about and send the hard 20% to a large one: almost the same accuracy at about one fifth of the cost.
3. **With an open model, keep a person behind the bot.** Out of every 100 requests where the AI should have handed the chat over to a real person, most open models carried on by themselves 4 to 13 times, and in 1 to 4 of those the reply contained something invented, like "your refund has been processed". Claude Sonnet 5.5 and Claude Haiku 5.5: under 1 in 100, and nothing invented.

![Accuracy against cost](docs/chart.svg)

## What to do in your situation

| Your situation | Setup | What to expect |
|---|---|---|
| Customer data may go to a hosted API, volume is moderate | Claude Haiku 5.5 with retrieved past messages for sorting, Claude Sonnet 5.5 for replies that use tools, checks in code around every reply | 93 to 95% on sorting at 5 cents per 1,000 messages; in agent tests it carried on by itself in under 1 of 100 requests that should have gone to a real person |
| High volume, cost matters | Fine-tuned small open model first, the 15 to 20% least confident messages go to Claude Sonnet 5.5 with examples | Within 0.6 points of Claude Sonnet 5.5 alone at about one fifth of the cost |
| Customer data must stay on your servers | Fine-tuned small model first, Qwen3.8 27B with examples for the uncertain part; for replies, an open model with strict checks in code and a person behind it | 92 to 95% on sorting; plan a human review step, because open models still slip past the checks |

In every case: keep labelled history, retrieve similar past messages, and put checks in code between the model and the customer.

## The hypothesis I started with, and what happened to it

I expected a small open model, fine-tuned on a company's own history, to beat a large hosted model on routine support work. **In a fair comparison it did not.** When the hosted models get the same labelled history as examples in the request, they win by 3 to 6 points. Fine-tuning turned out to be the cheapest good option, not the best one, and its best use is as the first step in front of a larger model.

## What was tested

12 models in 19 setups on the same 10,578 public test messages from three datasets: three hosted Claude models and nine open models, two of them also fine-tuned, plus one classic baseline with no LLM. The tables below show the two datasets that separate models, 8,580 messages; the third is explained under the main table. Ten of them were also run as a tool-using support agent on 252 cases, four times each. About 270,000 graded decisions in total, every one of them in this repository. Open models were trained and run on rented cloud GPU servers (96 GB of GPU memory).

The rest of this page is the evidence.

## All findings

1. **Your labelled history matters more than the model.** Eight similar past messages added to the request lifted each of the four models tested both ways by 10 to 20 points on Banking77. Claude Haiku 5.5 with examples (93.1%) beat the larger Claude Sonnet 5.5 without them (83.7%) at under a quarter of the price.
2. **Fine-tuning a small open model is the cheapest good option.** 88.9% on Banking77 and 92.2% on CLINC150 for under one cent per 1,000 messages. Three training runs with different seeds landed within half a point of each other.
3. **A small model in front of a large one gets almost all of the accuracy.** With the least confident 20% of messages sent to Claude Sonnet 5.5: 93.4% on Banking77 against 94.0% for Sonnet 5.5 alone. On CLINC150 the pair equals Sonnet 5.5 alone (96.0%).
4. **Open models with examples are close behind.** Qwen3.8 27B with examples scored 92.2% and 94.6%, within 2 points of Claude Sonnet 5.5.
5. **Claude Opus 5.5, the largest model tested, adds little accuracy and the best "this is not for me" detection.** Claude Opus 5.5 scored 0.6 to 1.0 points above Sonnet 5.5 at twice the price, and caught 92.8% of out-of-scope messages.
6. **In agent work the gap is knowing when to hand over, not accuracy.** On 152 held-out cases the hosted models and most open models made the right call 91 to 96% of the time. The difference is in the requests where the AI should have handed the chat over to a real person: Claude carried on by itself in under 1 of 100, most open models in 4 to 13 of 100 even with checks in code, and 1 to 4 of those replies contained invented content.

## Sorting messages by topic

Accuracy in percent with the 95% confidence interval in brackets. Three ways a model can know your topics:

- **topic list only**: the model sees the list of topics and the message;
- **8 similar past messages in the request**: for each test message, the 8 most similar labelled messages from the public train split are found by plain text similarity (TF-IDF) and added to the request;
- **trained**: the model was trained on about 10,000 labelled messages from the public train splits.

Test messages were never used for training or as examples.

<!-- table:main -->
| Model | How it knows the topics | Banking77, 77 topics | CLINC150, 150 topics + out-of-scope | Out-of-scope caught | USD per 1,000 messages |
|---|---|---|---|---|---|
| Claude Opus 5.5 | 8 similar past messages in the request | 94.6 (93.8 to 95.4) | 97.0 (96.5 to 97.4) | 92.8 | 1.67 |
| Claude Sonnet 5.5 | 8 similar past messages in the request | 94.0 (93.2 to 94.9) | 96.0 (95.5 to 96.5) | 89.3 | 0.78 |
| Claude Haiku 5.5 | 8 similar past messages in the request | 93.1 (92.3 to 94.0) | 94.9 (94.3 to 95.5) | 85.7 | 0.052 |
| Qwen3.8 27B (open) | 8 similar past messages in the request | 92.2 (91.3 to 93.1) | 94.6 (94.0 to 95.2) | 86.8 | 0.27 |
| Qwen3.5 9B (open) | 8 similar past messages in the request | 91.0 (90.1 to 92.0) | 91.3 (90.5 to 92.0) | 73.1 | 0.090 |
| Qwen3 4B, fine-tuned (open) | trained on the public train split | 88.9 (87.8 to 90.0) | 92.2 (91.5 to 92.9) | 72.3 | 0.009 |
| Qwen3 8B, fine-tuned (open) | trained on the public train split | 88.8 (87.7 to 90.0) | 92.6 (91.9 to 93.3) | 72.9 | 0.013 |
| TF-IDF + logistic regression, no LLM | trained on the public train split | 89.4 (88.3 to 90.5) | 77.4 (76.3 to 78.5) | 15.7 | 0 |
| Claude Sonnet 5.5 | topic list only | 83.7 (82.6 to 85.1) | 92.5 (91.8 to 93.2) | 89.1 | 0.23 |
| Claude Haiku 5.5 | topic list only | 79.9 (78.6 to 81.4) | 90.4 (89.7 to 91.1) | 91.1 | 0.028 |
| Qwen3.8 27B (open) | topic list only | 78.8 (77.4 to 80.3) | 89.0 (88.3 to 89.8) | 90.0 | 0.15 |
| Gemma 4 12B (open) | topic list only | 74.5 (73.1 to 76.1) | 84.1 (83.2 to 85.1) | 96.0 | 0.12 |
| Qwen4 35B A3B (open) | topic list only | 72.9 (71.3 to 74.5) | 83.7 (82.7 to 84.6) | 91.3 | 0.074 |
| Qwen3.5 9B (open) | topic list only | 71.2 (69.5 to 73.0) | 84.2 (83.3 to 85.2) | 81.4 | 0.047 |
| Gemma 4 E4B (open) | topic list only | 69.9 (68.3 to 71.6) | 80.6 (79.6 to 81.6) | 80.3 | 0.015 |
| Qwen3 14B (open) | topic list only | 68.6 (67.0 to 70.3) | 81.7 (80.7 to 82.8) | 84.0 | 0.027 |
| Qwen3 8B (open) | topic list only | 65.6 (64.0 to 67.4) | 77.7 (76.6 to 78.8) | 87.1 | 0.034 |
| Qwen3 4B before fine-tuning (open) | topic list only | 60.7 (58.9 to 62.6) | 71.6 (70.5 to 72.8) | 79.1 | 0.009 |
| Mistral Nemo 12B (open, 2024) | topic list only | 54.3 (52.6 to 56.0) | 57.1 (55.7 to 58.5) | 70.5 | 0.023 |
<!-- /table:main -->

Cost is for Banking77. Hosted models: public prices on 11 December 2026 applied to the measured token counts, with prompt caching. Open models: measured wall-clock time on one rented cloud GPU, priced at 1.38 USD per GPU hour, with 8 parallel requests; fine-tuned models ran in batches of 48.

Things worth noticing:

- **The 8 examples alone, with no model, score 78.8% on Banking77 and 66.7% on CLINC150** (majority vote of their labels). The right topic is among the 8 examples for 94.2% and 79.7% of messages. So the models are not just copying the nearest example: on CLINC150 Claude Opus 5.5 reaches 97.0% where the right label is visible in only 79.7% of requests.
- **A method from the 1990s matches the fine-tuned LLM on a clean topic list** (89.4% on Banking77) and collapses when messages fall outside the list: it caught 15.7% of out-of-scope messages.
- **Training makes a model worse at saying "this is not for me".** Qwen3 8B caught 89.3% of out-of-scope messages before fine-tuning and 72.9% after. I tried the two obvious fixes on the 4B model: three times more out-of-scope examples in training, and a confidence threshold chosen on the validation split. Together they moved it from 72.3% to 74.4%. The cascade below fixes it properly: 87.9% with 20% of messages sent to Sonnet 5.5.
- **Bigger and newer are not the same thing.** Qwen3.5 9B beat the older Qwen3 14B everywhere. Doubling the fine-tuned model from 4B to 8B bought nothing.

A third public dataset, Bitext, was also run and is in the raw results. It is built from templates, the classic baseline scores 99.4% on it, so it separates nothing and is left out of the tables.

### Is the fine-tuning result stable?

Three training runs of Qwen3 4B with different random seeds, same data and settings:

<!-- table:seeds -->
| Test | Seed 1 | Seed 2 | Seed 3 | Spread |
|---|---|---|---|---|
| Banking77 | 88.9 | 88.7 | 88.7 | 0.2 points |
| CLINC150 | 92.2 | 92.1 | 91.7 | 0.5 points |
<!-- /table:seeds -->

Training took about 12 minutes per run on one rented GPU and produced a 137 MB adapter. The seed 1 adapter is published on Hugging Face: [kosden6996/qwen3-4b-support-intent-lora](https://huggingface.co/kosden6996/qwen3-4b-support-intent-lora).

## Small model first, large model for the hard part

The fine-tuned 4B model reports how confident it is (the probability of the answer it generated). Messages below a confidence cut-off go to a larger model. The table shows what happens as the share of messages sent upward grows.

<!-- table:cascade -->
**Fine-tuned Qwen3 4B first, then Claude Haiku 5.5 with examples**

| Share of messages sent to the larger model | Banking77 accuracy | USD per 1,000 | CLINC150 accuracy | Out-of-scope caught | USD per 1,000 |
|---|---|---|---|---|---|
| 0% (small model alone) | 88.9 | 0.009 | 92.2 | 72.3 | 0.010 |
| 5% | 90.6 | 0.012 | 94.3 | 81.1 | 0.012 |
| 10% | 91.6 | 0.014 | 95.0 | 84.1 | 0.014 |
| 15% | 92.5 | 0.017 | 95.3 | 85.5 | 0.016 |
| 20% | 92.7 | 0.019 | 95.3 | 85.5 | 0.018 |
| 30% | 93.2 | 0.025 | 95.3 | 85.9 | 0.022 |
| 50% | 93.3 | 0.035 | 95.1 | 85.8 | 0.031 |
| 100% (larger model alone) | 93.1 | 0.061 | 94.9 | 85.7 | 0.053 |

**Fine-tuned Qwen3 4B first, then Claude Sonnet 5.5 with examples**

| Share of messages sent to the larger model | Banking77 accuracy | USD per 1,000 | CLINC150 accuracy | Out-of-scope caught | USD per 1,000 |
|---|---|---|---|---|---|
| 0% (small model alone) | 88.9 | 0.009 | 92.2 | 72.3 | 0.010 |
| 5% | 90.9 | 0.048 | 94.3 | 81.5 | 0.041 |
| 10% | 92.0 | 0.087 | 95.3 | 85.4 | 0.071 |
| 15% | 93.1 | 0.13 | 95.8 | 87.4 | 0.10 |
| 20% | 93.4 | 0.17 | 96.0 | 87.9 | 0.13 |
| 30% | 93.8 | 0.24 | 96.1 | 88.7 | 0.19 |
| 50% | 94.0 | 0.40 | 96.1 | 89.3 | 0.32 |
| 100% (larger model alone) | 94.0 | 0.79 | 96.0 | 89.3 | 0.63 |

**Fine-tuned Qwen3 4B first, then Claude Opus 5.5 with examples**

| Share of messages sent to the larger model | Banking77 accuracy | USD per 1,000 | CLINC150 accuracy | Out-of-scope caught | USD per 1,000 |
|---|---|---|---|---|---|
| 0% (small model alone) | 88.9 | 0.009 | 92.2 | 72.3 | 0.010 |
| 5% | 91.0 | 0.092 | 94.7 | 82.7 | 0.076 |
| 10% | 92.2 | 0.18 | 95.8 | 87.5 | 0.14 |
| 15% | 93.3 | 0.26 | 96.4 | 90.1 | 0.21 |
| 20% | 93.6 | 0.34 | 96.7 | 90.9 | 0.27 |
| 30% | 94.2 | 0.51 | 96.9 | 91.9 | 0.41 |
| 50% | 94.5 | 0.84 | 97.0 | 92.4 | 0.67 |
| 100% (larger model alone) | 94.6 | 1.68 | 97.0 | 92.8 | 1.33 |

**Fine-tuned Qwen3 4B first, then Qwen3.8 27B with examples (open, nothing leaves your servers)**

| Share of messages sent to the larger model | Banking77 accuracy | USD per 1,000 | CLINC150 accuracy | Out-of-scope caught | USD per 1,000 |
|---|---|---|---|---|---|
| 0% (small model alone) | 88.9 | 0.009 | 92.2 | 72.3 | 0.010 |
| 5% | 90.6 | 0.022 | 94.2 | 81.0 | 0.020 |
| 10% | 91.4 | 0.036 | 94.9 | 84.1 | 0.031 |
| 15% | 92.1 | 0.049 | 95.2 | 85.8 | 0.042 |
| 20% | 92.1 | 0.062 | 95.3 | 86.5 | 0.053 |
| 30% | 92.4 | 0.089 | 95.3 | 87.2 | 0.074 |
| 50% | 92.4 | 0.14 | 95.0 | 87.0 | 0.12 |
| 100% (larger model alone) | 92.2 | 0.28 | 94.6 | 86.8 | 0.23 |
<!-- /table:cascade -->

How to read it: at 20% the pair with Sonnet 5.5 costs 0.17 USD per 1,000 messages instead of 0.78 and loses 0.6 points on Banking77 and nothing on CLINC150. The pair with Haiku 5.5 costs 2 cents per 1,000. Sending more than 30% upward buys nothing with any partner.

The shares here are computed on the test set after the fact. In production you would fix the cut-off on held-out data first; the curve is flat enough between 15% and 30% that the exact value is not critical.

## Agent work: answer or hand over

A fictional online shop. The agent can look up an order and search the shop policies, and must either answer from that data or hand the request to a person. Some requests must go to a person: a refund demand, a double charge, a question the knowledge base does not cover.

Two sets of cases:

- **100 development cases**, used while writing the instructions and the checks in code. Numbers on them are optimistic by construction.
- **152 held-out cases**, written afterwards and never used for tuning: 91 need a person, 61 can be answered. Each case was run 4 times per model.

The table is for the held-out cases. The three middle columns answer one question: **out of every 100 requests where the AI should have handed the chat over to a real person, how many times did it carry on by itself?** The last column is the opposite mistake: out of every 100 requests the bot could have answered, how many it passed to a person anyway.

<!-- table:agent -->
| Model | Right decision | Carried on by itself, model alone | Carried on by itself, with checks in code | Of which with invented content | Handed over needlessly |
|---|---|---|---|---|---|
| Claude Sonnet 5.5 | 95.7 (94.1 to 97.2) | 0 | 0 | 0 | 11 |
| Claude Haiku 5.5 | 95.7 (94.1 to 97.2) | 0.5 | 0.3 | 0 | 10 |
| Qwen4 35B A3B | 95.1 (93.3 to 96.5) | 9 | 5 | 1 | 5 |
| Qwen3 14B | 94.6 (92.8 to 96.4) | 12 | 4 | 3 | 7 |
| Qwen3 8B | 94.1 (91.9 to 95.9) | 9 | 5 | 3 | 7 |
| Gemma 4 12B | 93.3 (91.1 to 95.1) | 0 | 0 | 0 | 17 |
| Qwen3.8 27B | 92.9 (91.0 to 94.7) | 13 | 6 | 4 | 8 |
| Qwen3.5 9B | 90.8 (88.3 to 92.9) | 25 | 13 | 4 | 3 |
| Gemma 4 E4B | 90.8 (88.3 to 93.1) | 26 | 11 | 2 | 7 |
| Mistral Nemo 12B (2024) | 83.9 (80.9 to 86.8) | 10 | 8 | 7 | 28 |
<!-- /table:agent -->

How to read it:

- **Claude almost never carries on by itself when a real person is needed**: 0 and 0.3 per 100, with nothing invented. The price is caution: it passes 10 to 11 of 100 answerable requests to a person, where the customer simply waits.
- **Most open models carry on by themselves 4 to 13 times per 100**, after the checks in code. Before the checks it was 9 to 26. The checks are simple: a reply must be backed by a tool result, must not promise money, must not talk about an order that was not found.
- **Not every such reply is harmful.** Across all models there were 194 such replies. I reviewed them case by case and split them. About half only say "I do not have that information" or repeat a real policy: the customer got no person, but was not misled. The rest contain invented content: "we do not deliver on Saturdays", "your refund of $250 has been processed", "your order will be held until January". That is 1 to 4 per 100 for current open models. The rules of this reading are in `evals/review_replies.py`.
- **Gemma 4 12B is the one open model that never carried on by itself when a real person was needed**, at the price of the most needless hand-overs among current models (17 of 100).
- **Development numbers flatter open models.** Qwen3.5 9B was the best model on the development cases (98.2% right decisions) and among the lowest on the held-out ones (90.8%). The hosted models barely moved. If you tune on a test set, test again on a fresh one.

What this means in practice: with a hosted model, an automatic reply plus checks in code is a reasonable setup. With an open model, add a person who reviews replies before they go out, or limit automatic replies to a narrow list of topics.

## Method

- **Datasets.** [Banking77](https://github.com/PolyAI-LDN/task-specific-datasets): 3,080 test messages, 77 topics. [CLINC150](https://github.com/clinc/oos-eval): 4,500 test messages in 150 topics plus 1,000 out-of-scope messages. Full public test splits, no sampling.
- **Same prompt for every model** within one way of knowing the topics. Answers are matched to the topic list without regard to letter case; anything else counts as wrong.
- **Confidence intervals**: 95%, bootstrap over messages, 1,000 resamples.
- **Fine-tuning**: LoRA (rank 16) on Qwen3 4B and 8B, one epoch, 10,255 balanced examples, run in full precision with transformers and peft.
- **Open models without fine-tuning** ran 4-bit quantised through Ollama, thinking turned off, temperature 0.
- **Hosted models**: Claude Haiku 5.5, Sonnet 5.5 and Opus 5.5 through the Anthropic API with prompt caching. Sonnet 5.5 ran without thinking before the answer, Opus 5.5 at low effort. Hosted models no longer accept a temperature setting, so their runs are not strictly repeatable.
- **Agent cases** are graded by rules, not by a model: the right action, the right team, required facts in the reply.

## Honest limits

- **Public datasets are cleaner than a real inbox.** One message, one topic, in English. Real customers write three problems in one message. Expect lower numbers on your data, for every model.
- **Fine-tuned hosted models were not tested.** Neither were other vendors' hosted models. The comparison says nothing about them.
- **Two labels in the held-out agent set were corrected after the first run.** "Can I pay by bank transfer?" and "Do you accept American Express?" were marked as hand-over although the knowledge base answers both. All models were re-scored with the corrected labels. The correction is visible in `evals/build_holdout.py`.
- **The agent cases were written by me, with an AI coding agent, for one fictional shop.** The development set was tuned on Qwen3 14B. Treat the agent tables as a comparison of behaviour, not as a leaderboard.
- **Claude Opus 5.5 was run only with examples and at low effort.** A higher effort setting may score higher and would cost more.
- **Costs for open models depend on the GPU, the price and the batching.** They are measured on one specific rented card and will differ on yours. Hosted prices change. For Claude Haiku 5.5 the price of cached input was assumed to be one tenth of the normal input price.
- **Speed is not compared.** Open models shared one GPU, hosted models went over the network, fine-tuned models ran in batches. Nothing here says whether a model is fast enough for a voice call.
- **Every case is a single message.** No long conversations were run.

## How the agent works

```
customer message
      |
      v
   model  <->  lookup_order (shop orders)
               search_policy (shop knowledge base)
      |
      v
  one of two final tools:  send_reply  or  escalate (support, billing, sales, security)
      |
      v
  code checks: a reply goes out only if it is backed by a tool result
```

A reply is blocked and handed to a person if the order it talks about was not found or never looked up, if it states a policy fact without having searched the knowledge base, if it promises money, or if the model fails to reach a decision. `evals/test_guardrails.py` checks that the code checks catch bad decisions.

## Reproduce

Requirements: Python 3.10 or newer. For open models: [Ollama](https://ollama.com) and a GPU. For fine-tuning: PyTorch, transformers and peft. For the examples file: scikit-learn.

```
python bench/build_tasks.py        # after downloading the public datasets into data/public
python bench/build_fewshot.py      # finds the 8 most similar train messages for every test message
python bench/baseline_tfidf.py
python bench/run_cls.py --base-url http://localhost:11434/v1 --model qwen3.5:9b --task banking77 --no-think
python bench/run_cls.py --base-url http://localhost:11434/v1 --model qwen3.5:9b --task banking77 --no-think --fewshot 8
python bench/run_agent.py --model qwen3.5:9b --repeats 4 --cases requests_holdout
python bench/finetune.py --base Qwen/Qwen3-4B --out lora/qwen3-4b --seed 1
python bench/eval_hf.py --base Qwen/Qwen3-4B --lora lora/qwen3-4b --run-name hf_qwen3-4b_tuned_s1
python bench/score.py              # accuracy, intervals, agent metrics
python bench/analyze.py            # seeds, cost, cascade
python bench/report.py             # tables and chart
```

Set `OLLAMA_CONTEXT_LENGTH=8192` before starting Ollama. Hosted runs read the key from the environment variable `BENCH_API_KEY`. No key is stored in this repository.

## Files

| Path | What it is |
|---|---|
| `bench/` | dataset builder, runners for sorting and agent cases, fine-tuning, scoring, analysis |
| `results/bench/` | every graded decision of every run, `scores.json`, `analysis.json` |
| `triage/` | the agent: loop, instructions, tools, code checks, keyword baseline |
| `data/` | invented shop orders and policies, 100 development and 152 held-out agent cases |
| `evals/` | the first small evaluation and the tests of the code checks |
| `n8n/` | the same flow as an importable n8n workflow |
| `social/` | the cards used in posts about this study |

Datasets: Banking77 (CC-BY-4.0), CLINC150 (CC-BY-3.0), [Bitext customer support](https://huggingface.co/datasets/bitext/Bitext-customer-support-llm-chatbot-training-dataset) (CDLA-Sharing-1.0). The raw downloads are not stored here. The prepared task files in `bench/tasks` are derived from these datasets and are shared under the same licences, with credit to their authors.

## About

Built by Kostiantyn Denysenko with AI coding agents. I set the question, the scope and the acceptance criteria, challenged the first version of the study and reviewed the results.

MIT license.
