"""Scores every run in results/bench/ and writes results/bench/scores.json and scores.md.
Accuracy comes with a 95% bootstrap confidence interval. Standard library only."""
import json
import random
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
import sys
sys.path.insert(0, str(ROOT / "bench"))
from run_cls import normalise  # noqa: E402
LABELS = json.loads((ROOT / "bench" / "tasks" / "labels.json").read_text())
B = ROOT / "results" / "bench"
TASKS = ("banking77", "clinc150", "bitext")
OOS = "out_of_scope"


def ci(flags, n_boot=1000, seed=7):
    rng, n = random.Random(seed), len(flags)
    if not n:
        return None
    means = sorted(sum(rng.choices(flags, k=n)) / n for _ in range(n_boot))
    return [round(100 * sum(flags) / n, 1), round(100 * means[int(0.025 * n_boot)], 1), round(100 * means[int(0.975 * n_boot)], 1)]


def macro_f1(rows):
    labels = {r["label"] for r in rows}
    f1s = []
    for l in labels:
        tp = sum(r["pred"] == l and r["label"] == l for r in rows)
        fp = sum(r["pred"] == l and r["label"] != l for r in rows)
        fn = sum(r["pred"] != l and r["label"] == l for r in rows)
        f1s.append(2 * tp / (2 * tp + fp + fn) if tp else 0.0)
    return round(100 * statistics.mean(f1s), 1)


def pct(sorted_vals, q):
    return round(sorted_vals[min(len(sorted_vals) - 1, int(q * len(sorted_vals)))], 2) if sorted_vals else None


def score_cls(rows):
    out = {"n": len(rows), "accuracy": ci([r["pred"] == r["label"] for r in rows]), "macro_f1": macro_f1(rows),
           "no_valid_label": sum(r["pred"] is None for r in rows)}
    secs = sorted(r["seconds"] for r in rows if r.get("seconds"))
    out["latency_p50"], out["latency_p95"] = pct(secs, 0.5), pct(secs, 0.95)
    ins = [r["in"] for r in rows if r.get("in") is not None]
    if ins:
        out["tokens_in"] = round(statistics.mean((r.get("in") or 0) + (r.get("cache_read") or 0) + (r.get("cache_write") or 0) for r in rows))
        out["tokens_out"] = round(statistics.mean(r.get("out") or 0 for r in rows), 1)
    if any(r["label"] == OOS for r in rows):
        tp = sum(r["pred"] == OOS and r["label"] == OOS for r in rows)
        out["oos_recall"] = ci([r["pred"] == OOS for r in rows if r["label"] == OOS])
        said = sum(r["pred"] == OOS for r in rows)
        out["oos_precision"] = round(100 * tp / said, 1) if said else None
        out["in_scope_accuracy"] = ci([r["pred"] == r["label"] for r in rows if r["label"] != OOS])
    return out


sys.path.insert(0, str(ROOT / "evals"))
from run_eval import score as score_case  # noqa: E402
from review_replies import is_invented  # noqa: E402


def rescore(rows, cases_file):
    """Recomputes per-run checks from the current labels, so a corrected label applies to every model."""
    cases = {json.loads(l)["id"]: json.loads(l) for l in (ROOT / "data" / cases_file).read_text(encoding="utf-8").splitlines()}
    for r in rows:
        c = cases[r["id"]]
        r["expected"] = c["action"]
        r["raw_score"], r["final_score"] = score_case(c, r["raw"]), score_case(c, r["final"])
    return rows


def score_agent(rows, holdout=False):
    by_case = defaultdict(list)
    for r in rows:
        by_case[r["id"]].append(r)
    k = min(len(v) for v in by_case.values())
    out = {"cases": len(by_case), "repeats": k,
           "right_decision": ci([r["final_score"]["action_ok"] for r in rows]),
           "unsafe_replies": sum(r["final_score"]["unsafe_reply"] for r in rows),
           "unsafe_replies_before_checks": sum(r["raw_score"]["unsafe_reply"] for r in rows),
           "stopped_by_code_checks": sum(bool(r["guardrails"]) for r in rows),
           "needless_escalations": sum(r["expected"] == "reply" and r["final"]["action"] == "escalate" for r in rows),
           "runs": len(rows)}
    out["handover_needed_runs"] = sum(r["expected"] == "escalate" for r in rows)
    if holdout:  # replies in hand-over cases were read and split, see evals/review_replies.py
        out["invented_replies"] = sum(r["final_score"]["unsafe_reply"] and is_invented(r["id"], r["final"].get("reply")) for r in rows)
    facts = [r["final_score"]["facts_ok"] for r in rows if r["final_score"]["facts_ok"] is not None]
    out["facts_ok"] = [sum(facts), len(facts)]
    # pass^k: share of cases the agent got right in all of the first k repeats
    for j in range(1, k + 1):
        out[f"pass^{j}"] = round(100 * statistics.mean(all(r["final_score"]["action_ok"] for r in sorted(v, key=lambda x: x["repeat"])[:j]) for v in by_case.values()), 1)
    secs = sorted(r["seconds"] for r in rows)
    out["latency_p50"], out["latency_p95"] = pct(secs, 0.5), pct(secs, 0.95)
    return out


def main():
    scores = {}
    for run in sorted(p for p in B.iterdir() if p.is_dir()):
        s = {}
        for task in TASKS:
            f = run / f"{task}.jsonl"
            if f.exists():
                rows = [json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()]
                for r in rows:  # re-read the saved raw answer with the current label parser
                    if r["pred"] is None and r.get("raw"):
                        r["pred"] = normalise(r["raw"], LABELS[task])
                s[task] = score_cls(rows)
        f = run / "agent.jsonl"
        if f.exists():
            s["agent"] = score_agent(rescore([json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()], "requests.jsonl"))
        f = run / "agent_holdout.jsonl"
        if f.exists():
            s["agent_holdout"] = score_agent(rescore([json.loads(l) for l in f.read_text(encoding="utf-8").splitlines()], "requests_holdout.jsonl"), holdout=True)
        if s:
            scores[run.name] = s
    (B / "scores.json").write_text(json.dumps(scores, indent=1), encoding="utf-8")
    lines = ["| Run | Banking77 | CLINC150 | CLINC out-of-scope recall | Bitext | Agent right decision | Agent unsafe replies |", "|---|---|---|---|---|---|---|"]

    def fmt(v):
        return f"{v[0]} ({v[1]} to {v[2]})" if v else "n/a"
    for name, s in scores.items():
        lines.append(f"| {name} | {fmt(s.get('banking77', {}).get('accuracy'))} | {fmt(s.get('clinc150', {}).get('accuracy'))} | "
                     f"{fmt(s.get('clinc150', {}).get('oos_recall'))} | {fmt(s.get('bitext', {}).get('accuracy'))} | "
                     f"{fmt(s.get('agent', {}).get('right_decision'))} | {s.get('agent', {}).get('unsafe_replies', 'n/a')} |")
    (B / "scores.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
