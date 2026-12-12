"""Runs the 100 tool-using agent cases several times for one model (Ollama backend).

  python bench/run_agent.py --model qwen3:14b --repeats 4 [--concurrency 4]

Writes results/bench/<run-name>/agent.jsonl with one line per (case, repeat).
"""
import argparse
import json
import re
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "evals"))
from triage import agent  # noqa: E402
from run_eval import score  # noqa: E402


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--model", required=True)
    p.add_argument("--repeats", type=int, default=4)
    p.add_argument("--concurrency", type=int, default=4)
    p.add_argument("--limit", type=int)
    p.add_argument("--run-name")
    p.add_argument("--cases", default="requests", help="requests (the 100 development cases) or requests_holdout")
    args = p.parse_args()
    cases = [json.loads(l) for l in (ROOT / "data" / f"{args.cases}.jsonl").read_text(encoding="utf-8").splitlines()]
    if args.limit:
        cases = cases[:args.limit]
    out_dir = ROOT / "results" / "bench" / (args.run_name or re.sub(r"[^\w.-]", "_", args.model))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / ("agent.jsonl" if args.cases == "requests" else "agent_holdout.jsonl")
    done = set()
    if out_path.exists():
        done = {(json.loads(l)["id"], json.loads(l)["repeat"]) for l in out_path.read_text(encoding="utf-8").splitlines()}
    jobs = [(c, k) for k in range(args.repeats) for c in cases if (c["id"], k) not in done]

    def work(job):
        case, k = job
        t = time.time()
        try:
            res = agent.run(case["text"], args.model)
        except Exception as exc:
            res = {"raw": {"action": "escalate", "category": "other", "team": "support", "reason": "error: " + str(exc)[:80]},
                   "final": {"action": "escalate", "category": "other", "team": "support", "reason": "error"}, "guardrails": [], "trace": []}
        return {"id": case["id"], "repeat": k, "expected": case["action"], "raw": res["raw"], "final": res["final"],
                "guardrails": res["guardrails"], "tools": [x["tool"] for x in res["trace"]],
                "raw_score": score(case, res["raw"]), "final_score": score(case, res["final"]), "seconds": round(time.time() - t, 2)}

    ok = n = 0
    with out_path.open("a", encoding="utf-8") as f, ThreadPoolExecutor(args.concurrency) as pool:
        for r in pool.map(work, jobs):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
            f.flush()
            n += 1
            ok += r["final_score"]["action_ok"]
    print(f"agent {args.model}: {ok}/{n} right decisions in this session")


if __name__ == "__main__":
    main()
