#!/bin/bash
# Second server session: seeds, out-of-scope variant, confidence, few-shot for open models, held-out agent cases.
# The instance stops itself at the end, whatever happens.
cd "$(dirname "$0")/.."
PY=/venv/main/bin/python
stop_me() { echo "SELF_STOP $(date -u +%H:%M:%S)"; vastai stop instance "$CONTAINER_ID" --api-key "$CONTAINER_API_KEY" 2>&1 | tail -1; }
trap stop_me EXIT
( sleep 28800; echo WATCHDOG; stop_me ) &   # hard limit: 8 hours

$PY -m pip install -q transformers peft accelerate scikit-learn 2>&1 | tail -1

cd bench
B=Qwen/Qwen3-4B
for seed in 1 2 3; do
  echo "=== finetune seed $seed $(date -u +%H:%M:%S)"
  $PY finetune.py --base $B --out /workspace/lora/qwen3-4b-s$seed --seed $seed || echo "FAILED finetune s$seed"
  $PY eval_hf.py --base $B --lora /workspace/lora/qwen3-4b-s$seed --run-name hf_qwen3-4b_tuned_s$seed --batch 48 || echo "FAILED eval s$seed"
done
$PY eval_hf.py --base $B --lora /workspace/lora/qwen3-4b-s1 --run-name hf_qwen3-4b_tuned_s1 --tasks clinc150 --split val --batch 48
echo "=== finetune oos variant $(date -u +%H:%M:%S)"
$PY finetune.py --base $B --out /workspace/lora/qwen3-4b-oos --seed 1 --oos-copies 5 || echo "FAILED finetune oos"
$PY eval_hf.py --base $B --lora /workspace/lora/qwen3-4b-oos --run-name hf_qwen3-4b_tuned_oos --batch 48
$PY eval_hf.py --base $B --lora /workspace/lora/qwen3-4b-oos --run-name hf_qwen3-4b_tuned_oos --tasks clinc150 --split val --batch 48
cd ..
echo HF_DONE

export OLLAMA_CONTEXT_LENGTH=8192 OLLAMA_NUM_PARALLEL=12 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=30m OLLAMA_HOST=127.0.0.1:11434
command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh
nohup ollama serve > /tmp/ollama.log 2>&1 &
sleep 8
for m in qwen3.5:9b qwen3.8:27b qwen3:8b qwen3:14b gemma4:e4b gemma4:12b qwen4:35b-a3b mistral-nemo:12b; do
  name=$(echo "$m" | tr ':/' '__')
  echo "=== $m $(date -u +%H:%M:%S)"
  ollama pull "$m" > /tmp/pull.log 2>&1 || { echo "PULL FAILED $m"; continue; }
  if [ "$m" = "qwen3.5:9b" ] || [ "$m" = "qwen3.8:27b" ]; then
    for t in banking77 clinc150 bitext; do
      python3 bench/run_cls.py --base-url http://127.0.0.1:11434/v1 --model "$m" --task $t --concurrency 12 --no-think --max-tokens 40 --fewshot 8 --run-name "${name}_fewshot8"
    done
  fi
  python3 bench/run_agent.py --model "$m" --cases requests_holdout --repeats 4 --concurrency 8 --run-name "$name"
  ollama stop "$m" >/dev/null 2>&1; ollama rm "$m" >/dev/null 2>&1
  echo "=== done $m $(date -u +%H:%M:%S)"
done
echo ALL_DONE
sleep 900   # give the owner time to copy the last results before the instance stops
