"""Runs one model over one classification task through an OpenAI-compatible endpoint
(vLLM on a rented server, or Ollama locally). Standard library only.

  python bench/run_cls.py --base-url http://localhost:8000/v1 --model NAME --task banking77 [--limit 50]

Writes results/bench/<run-name>/<task>.jsonl, one line per message, and can resume an interrupted run.
The API key, if the endpoint needs one, is read from the environment variable BENCH_API_KEY.
"""
import argparse
import json
import os
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DOMAIN = {"banking77": "a retail bank", "clinc150": "a general-purpose assistant", "bitext": "an online shop"}


def system_prompt(task, labels):
    extra = ""
    if "out_of_scope" in labels:
        extra = " If the message does not fit any other label, answer out_of_scope."
    return (f"You classify customer messages for {DOMAIN[task]}. Choose exactly one label from the list below."
            f"{extra} Answer with the label only, nothing else.\n\nLabels:\n" + "\n".join(labels))


def normalise(answer, labels):
    a = re.sub(r"<think>.*?</think>", "", answer or "", flags=re.S).strip().strip("`\"'. ").lower()
    a = a.splitlines()[-1].strip() if a else a
    a = a.replace(" ", "_")
    lower = {l.lower(): l for l in labels}  # one Banking77 label starts with a capital letter
    if a in lower:
        return lower[a]
    if a + "?" in labels:  # one Banking77 label ends with a question mark
        return a + "?"
    hits = [l for l in labels if l.lower() in a]
    return max(hits, key=len) if hits else None


def call_anthropic(args, system, text):
    """Native Anthropic Messages API with prompt caching for the long label list."""
    body = {"model": args.model, "max_tokens": args.max_tokens,
            "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
            "messages": [{"role": "user", "content": text}]}
    if "opus" in args.model or "fable" in args.model:
        body["output_config"] = {"effort": "low"}  # top-tier models: low effort, so they answer without long thinking
    elif "haiku" not in args.model:
        body["thinking"] = {"type": "between_tools"}  # no thinking before the answer; Haiku does not think by default
    headers = {"Content-Type": "application/json", "anthropic-version": "2023-06-01",
               "x-api-key": os.environ["BENCH_API_KEY"]}
    req = urllib.request.Request("https://api.anthropic.com/v1/messages", json.dumps(body).encode(), headers)
    err = ""
    for attempt in range(6):
        try:
            t = time.time()
            with urllib.request.urlopen(req, timeout=300) as r:
                out = json.loads(r.read())
            u = out.get("usage") or {}
            usage = {"prompt_tokens": u.get("input_tokens"), "completion_tokens": u.get("output_tokens"),
                     "cache_read": u.get("cache_read_input_tokens"), "cache_write": u.get("cache_creation_input_tokens")}
            answer = "".join(b.get("text", "") for b in out.get("content", []) if b.get("type") == "text")
            return answer, time.time() - t, usage
        except Exception as exc:
            err = str(exc)
            if "400" in err:  # a malformed request will not fix itself
                break
            time.sleep(3 * (attempt + 1))
    return "ERROR: " + err, 0.0, {}


def call(args, system, text):
    if args.anthropic:
        return call_anthropic(args, system, text)
    body = {"model": args.model, "max_tokens": args.max_tokens,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": text}]}
    if not args.no_temperature:
        body["temperature"] = 0
    if args.no_think:
        body["chat_template_kwargs"] = {"enable_thinking": False}
        body["reasoning_effort"] = "none"  # Ollama; vLLM uses chat_template_kwargs
    headers = {"Content-Type": "application/json"}
    if os.environ.get("BENCH_API_KEY"):
        headers["Authorization"] = "Bearer " + os.environ["BENCH_API_KEY"]
    req = urllib.request.Request(args.base_url.rstrip("/") + "/chat/completions", json.dumps(body).encode(), headers)
    for attempt in range(4):
        try:
            t = time.time()
            with urllib.request.urlopen(req, timeout=300) as r:
                out = json.loads(r.read())
            usage = out.get("usage") or {}
            return out["choices"][0]["message"].get("content") or "", time.time() - t, usage
        except Exception as exc:  # network or server hiccup: wait and retry
            err = str(exc)
            time.sleep(2 * (attempt + 1))
    return "ERROR: " + err, 0.0, {}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--base-url", default="")
    p.add_argument("--model", required=True)
    p.add_argument("--task", required=True, choices=list(DOMAIN))
    p.add_argument("--run-name")
    p.add_argument("--limit", type=int)
    p.add_argument("--concurrency", type=int, default=16)
    p.add_argument("--max-tokens", type=int, default=24)
    p.add_argument("--anthropic", action="store_true", help="use the native Anthropic API instead of an OpenAI-compatible one")
    p.add_argument("--fewshot", type=int, default=0, help="put this many retrieved train examples into each request")
    p.add_argument("--split", default="test")
    p.add_argument("--no-think", action="store_true")
    p.add_argument("--no-temperature", action="store_true", help="for hosted models that no longer accept temperature")
    args = p.parse_args()

    labels = json.loads((ROOT / "bench" / "tasks" / "labels.json").read_text())[args.task]
    rows = [json.loads(l) for l in (ROOT / "bench" / "tasks" / f"{args.task}_{args.split}.jsonl").read_text(encoding="utf-8").splitlines()]
    if args.limit:
        step = max(1, len(rows) // args.limit)
        rows = rows[::step][:args.limit]
    out_dir = ROOT / "results" / "bench" / (args.run_name or re.sub(r"[^\w.-]", "_", args.model))
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{args.task}.jsonl"
    done = set()
    if out_path.exists():
        done = {json.loads(l)["id"] for l in out_path.read_text(encoding="utf-8").splitlines()}
    todo = [r for r in rows if r["id"] not in done]
    system = system_prompt(args.task, labels)

    shots = {}
    if args.fewshot:
        # {id: [[text, label], ...]}: the most similar labelled messages from the train split, see bench/build_fewshot.py
        shots = json.loads((ROOT / "bench" / "tasks" / f"{args.task}_fewshot.json").read_text(encoding="utf-8"))

    def user_text(r):
        ex = shots.get(r["id"], [])[:args.fewshot] if args.fewshot else []
        if not ex:
            return r["text"]
        lines = "\n".join(f"Message: {t}\nLabel: {l}" for t, l in ex)
        return f"Similar past messages with their correct labels:\n\n{lines}\n\nNow classify this message.\nMessage: {r['text']}"

    def work(r):
        answer, seconds, usage = call(args, system, user_text(r))
        pred = normalise(answer, labels)
        return {"id": r["id"], "label": r["label"], "pred": pred, "raw": answer[:80], "seconds": round(seconds, 3),
                "in": usage.get("prompt_tokens"), "out": usage.get("completion_tokens"),
                "cache_read": usage.get("cache_read"), "cache_write": usage.get("cache_write")}

    t0, correct, n = time.time(), 0, 0
    with out_path.open("a", encoding="utf-8") as f, ThreadPoolExecutor(args.concurrency) as pool:
        for res in pool.map(work, todo):
            f.write(json.dumps(res, ensure_ascii=False) + "\n")
            n += 1
            correct += res["pred"] == res["label"]
    print(f"{args.task}: {correct}/{n} correct in this session, {round(time.time() - t0)} s, file {out_path}")


if __name__ == "__main__":
    main()
