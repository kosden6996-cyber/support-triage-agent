#!/bin/bash
# Stage 1 on the rented GPU server: open models out of the box through Ollama.
# Usage: bash bench/server_stage1.sh "model1 model2 ..."
set -u
cd "$(dirname "$0")/.."
export OLLAMA_NUM_PARALLEL=8 OLLAMA_MAX_LOADED_MODELS=1 OLLAMA_KEEP_ALIVE=30m OLLAMA_HOST=127.0.0.1:11434
if ! command -v ollama >/dev/null; then curl -fsSL https://ollama.com/install.sh | sh; fi
pgrep -x ollama >/dev/null || (nohup ollama serve > /tmp/ollama.log 2>&1 &)
sleep 5
for m in $1; do
  name=$(echo "$m" | tr ':/' '__')
  echo "=== $m $(date -u +%H:%M:%S)"
  ollama pull "$m" > /tmp/pull.log 2>&1 || { echo "PULL FAILED $m"; tail -2 /tmp/pull.log; continue; }
  for t in banking77 clinc150 bitext; do
    python3 bench/run_cls.py --base-url http://127.0.0.1:11434/v1 --model "$m" --task $t --concurrency 8 --no-think --max-tokens 40 --run-name "$name"
  done
  python3 bench/run_agent.py --model "$m" --repeats 4 --concurrency 6 --run-name "$name"
  ollama stop "$m" >/dev/null 2>&1
  ollama rm "$m" >/dev/null 2>&1   # free the disk for the next model
  echo "=== done $m $(date -u +%H:%M:%S)"
done
echo ALL_DONE
