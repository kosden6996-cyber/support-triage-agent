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

| Test | Seed 1 | Seed 2 | Seed 3 | Spread |
|---|---|---|---|---|
| Banking77 | 88.9 | 88.7 | 88.7 | 0.2 points |
| CLINC150 | 92.2 | 92.1 | 91.7 | 0.5 points |
