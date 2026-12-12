#!/bin/bash
# Stage 2 on the rented GPU server: the same small models before and after LoRA fine-tuning.
# Waits for stage 1 to finish, frees the GPU, then for each model: test as is, fine-tune, test again.
cd "$(dirname "$0")/.."
PY=/venv/main/bin/python
while ! grep -q ALL_DONE /workspace/stage1.log; do sleep 30; done
pkill -x ollama; sleep 10
cd bench
for pair in "Qwen/Qwen3-4B qwen3-4b" "Qwen/Qwen3-8B qwen3-8b"; do
  set -- $pair
  echo "=== base $1 $(date -u +%H:%M:%S)"
  $PY eval_hf.py --base "$1" --run-name "hf_$2_base" --batch 48 || echo "FAILED base $1"
  echo "=== finetune $1 $(date -u +%H:%M:%S)"
  $PY finetune.py --base "$1" --out "/workspace/lora/$2" --per-label 40 --batch 8 || echo "FAILED finetune $1"
  echo "=== tuned $1 $(date -u +%H:%M:%S)"
  $PY eval_hf.py --base "$1" --lora "/workspace/lora/$2" --run-name "hf_$2_tuned" --batch 48 || echo "FAILED tuned $1"
done
echo STAGE2_DONE
