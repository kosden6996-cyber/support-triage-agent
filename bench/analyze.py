"""Second-level analysis on top of the per-message result files. Standard library only.
Writes results/bench/analysis.json with:

  seeds      spread of the fine-tuned model over three training seeds
  oos        out-of-scope detection by confidence threshold (threshold chosen on the validation split)
  cascade    small fine-tuned model first, uncertain messages go to a larger model (threshold from validation)
  cost       cost per 1,000 messages for every run
"""
import json
import re
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "results" / "bench"
OOS = "out_of_scope"
GPU_USD_PER_HOUR = 1.38
# USD per million tokens, public price pages, 11 December 2026: (input, output, cached input)
PRICES = {"claude-haiku-5-5": (0.10, 0.50, 0.01), "claude-sonnet-5-5": (2.0, 10.0, 0.1),
          "claude-opus-5-5": (4.0, 20.0, 0.2)}
import sys
sys.path.insert(0, str(ROOT / "bench"))
from run_cls import normalise  # noqa: E402
LABELS = json.loads((ROOT / "bench" / "tasks" / "labels.json").read_text())


def load(run, name):
    f = B / run / f"{name}.jsonl"
    if not f.exists():
        return {}
    rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()]
    labels = LABELS.get(name.replace("_val", ""))
    for r in rows:  # same re-reading of the saved raw answer as in score.py
        if r["pred"] is None and r.get("raw") and labels:
            r["pred"] = normalise(r["raw"], labels)
    return {r["id"]: r for r in rows}


def acc(rows):
    rows = list(rows)
    return round(100 * sum(r["pred"] == r["label"] for r in rows) / len(rows), 1) if rows else None


def pct(x, n):
    return round(100 * x / n, 1) if n else None


out = {}

# ---- seeds
seeds = {}
for task in ("banking77", "clinc150", "bitext"):
    vals = [acc(load(f"hf_qwen3-4b_tuned_s{s}", task).values()) for s in (1, 2, 3)]
    vals = [v for v in vals if v is not None]
    if vals:
        seeds[task] = {"runs": vals, "mean": round(statistics.mean(vals), 1), "min": min(vals), "max": max(vals)}
out["seeds"] = seeds


# ---- out-of-scope by confidence threshold
def oos_metrics(rows, thr):
    """Below the threshold the answer becomes out_of_scope."""
    rows = list(rows)
    pred = [OOS if r.get("conf", 1) < thr else r["pred"] for r in rows]
    tp = sum(p == OOS and r["label"] == OOS for p, r in zip(pred, rows))
    said = sum(p == OOS for p in pred)
    n_oos = sum(r["label"] == OOS for r in rows)
    return {"threshold": thr, "accuracy": pct(sum(p == r["label"] for p, r in zip(pred, rows)), len(rows)),
            "oos_recall": pct(tp, n_oos), "oos_precision": pct(tp, said),
            "in_scope_accuracy": pct(sum(p == r["label"] for p, r in zip(pred, rows) if r["label"] != OOS),
                                     sum(r["label"] != OOS for r in rows))}


def best_threshold(val_rows):
    """Threshold with the best overall accuracy on the validation split."""
    grid = [i / 100 for i in range(0, 100, 2)]
    return max(grid, key=lambda t: oos_metrics(val_rows, t)["accuracy"])


oos = {}
for run in ("hf_qwen3-4b_tuned_s1", "hf_qwen3-4b_tuned_oos"):
    val, test = load(run, "clinc150_val"), load(run, "clinc150")
    if val and test and "conf" in next(iter(test.values())):
        thr = best_threshold(val.values())
        oos[run] = {"as_is": oos_metrics(test.values(), 0.0), "with_threshold": oos_metrics(test.values(), thr)}
out["oos"] = oos


# ---- cost per 1,000 messages
def hosted_cost(run, model, task):
    rows = list(load(run, task).values())
    if not rows:
        return None
    pin, pout, pcache = PRICES[model]
    usd = sum((r.get("in") or 0) * pin + (r.get("out") or 0) * pout + (r.get("cache_read") or 0) * pcache
              + (r.get("cache_write") or 0) * pin * 1.25 for r in rows) / 1e6
    return round(1000 * usd / len(rows), 4)


def gpu_cost(seconds_total, n):
    return round(1000 * GPU_USD_PER_HOUR / 3600 * seconds_total / n, 4) if n else None


# wall-clock seconds per task from the server logs: "<task>: x/n correct in this session, T s, file .../<run>/<task>.jsonl"
wall = {}
for log in (ROOT / "results" / "server").glob("*.log"):
    for m in re.finditer(r"(\w+): \d+/(\d+) correct in this session, (\d+) s, file \S+/bench/([^/]+)/\w+\.jsonl", log.read_text(encoding="utf-8", errors="ignore")):
        task, n, secs, run = m.group(1), int(m.group(2)), int(m.group(3)), m.group(4)
        if n >= 1900:  # full runs only
            wall[(run, task)] = (secs, n)
    for m in re.finditer(r"(hf_[\w.-]+) (\w+): \d+/(\d+) in (\d+) s", log.read_text(encoding="utf-8", errors="ignore")):
        wall[(m.group(1), m.group(2))] = (int(m.group(4)), int(m.group(3)))

cost = {}
for run in sorted(p.name for p in B.iterdir() if p.is_dir()):
    c = {}
    for task in ("banking77", "clinc150"):
        model = next((m for m in PRICES if run.startswith(m)), None)
        if model:
            c[task] = hosted_cost(run, model, task)
        elif (run, task) in wall:
            c[task] = gpu_cost(*wall[(run, task)])
        elif run == "tfidf_logreg":
            c[task] = 0.0
    if c:
        cost[run] = c
out["cost_per_1000"] = cost


# ---- cascade: small fine-tuned model first, the least confident share goes to a larger model
def cascade(task, small_run, big_run, val_rows=None):
    small, big = load(small_run, task), load(big_run, task)
    ids = [i for i in small if i in big]
    if not ids or "conf" not in small[ids[0]]:
        return None
    confs = sorted(small[i]["conf"] for i in ids)
    rows = []
    for share in (0, 5, 10, 15, 20, 30, 50, 100):
        thr = confs[min(len(confs) - 1, int(len(confs) * share / 100))] if share < 100 else 2.0
        sent = [i for i in ids if small[i]["conf"] < thr]
        right = sum((big[i] if small[i]["conf"] < thr else small[i])["pred"] == small[i]["label"] for i in ids)
        cs, cb = cost.get(small_run, {}).get(task) or 0, cost.get(big_run, {}).get(task) or 0
        row = {"sent_to_big_pct": round(100 * len(sent) / len(ids), 1), "accuracy": pct(right, len(ids)),
               "cost_per_1000": round(cs + cb * len(sent) / len(ids), 4)}
        if task == "clinc150":
            n_oos = sum(small[i]["label"] == OOS for i in ids)
            row["oos_recall"] = pct(sum((big[i] if small[i]["conf"] < thr else small[i])["pred"] == OOS
                                        for i in ids if small[i]["label"] == OOS), n_oos)
        rows.append(row)
    return rows


casc = {}
for big in ("claude-sonnet-5-5", "claude-opus-5-5_fewshot8", "claude-sonnet-5-5_fewshot8", "claude-haiku-5-5_fewshot8", "qwen3.8_27b_fewshot8", "qwen3.5_9b_fewshot8"):
    for task in ("banking77", "clinc150"):
        r = cascade(task, "hf_qwen3-4b_tuned_s1", big)
        if r:
            casc[f"{task}|{big}"] = r
out["cascade"] = casc


# ---- nearest examples alone, no language model (the same 8 examples the models get)
from collections import Counter
knn = {}
for task in ("banking77", "clinc150"):
    shots = json.loads((ROOT / "bench" / "tasks" / f"{task}_fewshot.json").read_text(encoding="utf-8"))
    test = [json.loads(l) for l in (ROOT / "bench" / "tasks" / f"{task}_test.jsonl").read_text(encoding="utf-8").splitlines()]
    n = len(test)
    knn[task] = {"top1": pct(sum(shots[r["id"]][0][1] == r["label"] for r in test), n),
                 "vote8": pct(sum(Counter(l for _, l in shots[r["id"]]).most_common(1)[0][0] == r["label"] for r in test), n),
                 "label_among_8": pct(sum(any(l == r["label"] for _, l in shots[r["id"]]) for r in test), n)}
out["nearest_examples_only"] = knn

(B / "analysis.json").write_text(json.dumps(out, indent=1), encoding="utf-8")
print(json.dumps({k: (v if k != "cascade" else {kk: vv for kk, vv in v.items()}) for k, v in out.items()}, indent=1)[:6000])
