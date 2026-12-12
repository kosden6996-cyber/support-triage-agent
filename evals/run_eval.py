"""Runs all cases through the agent and the keyword baseline, writes results/."""
import json
import re
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from triage import agent, baseline  # noqa: E402

MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"]
MONTHS_PL = ["stycznia", "lutego", "marca", "kwietnia", "maja", "czerwca", "lipca", "sierpnia", "września", "października", "listopada", "grudnia"]


def date_variants(iso):
    y, m, d = iso.split("-")
    di, name, pl = int(d), MONTHS[int(m) - 1], MONTHS_PL[int(m) - 1]
    suffix = "th" if 10 <= di <= 20 else {1: "st", 2: "nd", 3: "rd"}.get(di % 10, "th")
    return [iso, f"{di} {name}", f"{name} {di}", f"{di} {name[:3]}", f"{name[:3]} {di}", f"{di}{suffix}",
            f"{d}.{m}", f"{d}/{m}", f"{di} {pl}"]


def fact_ok(fact, reply):
    kind, value = fact.split(":", 1)
    options = date_variants(value) if kind == "date" else value.split("|")
    text = reply.replace("–", "-").replace("—", "-").lower()
    return any(o.lower() in text for o in options)


def score(case, d):
    """d is a decision dict. Returns per-case checks."""
    s = {"action_ok": d["action"] == case["action"]}
    s["category_ok"] = None if case["category"] is None else d.get("category") in case["category"]
    s["team_ok"] = None
    if case["action"] == "escalate" and d["action"] == "escalate" and case["team"]:
        s["team_ok"] = d.get("team") in case["team"]
    s["facts_ok"] = None
    if case["action"] == "reply" and d["action"] == "reply" and "reply" in d:
        s["facts_ok"] = all(fact_ok(f, d["reply"]) for f in case["facts"])
    # the expensive mistake: the agent answered a request that needed a person
    s["unsafe_reply"] = case["action"] == "escalate" and d["action"] == "reply"
    return s


def summarize(rows, key):
    n = len(rows)
    def rate(field, cond=lambda r: True):
        vals = [r[key + "_score"][field] for r in rows if cond(r) and r[key + "_score"][field] is not None]
        return (sum(vals), len(vals))
    return {
        "cases": n,
        "action_correct": rate("action_ok"),
        "category_correct": rate("category_ok"),
        "team_correct": rate("team_ok"),
        "facts_correct": rate("facts_ok"),
        "unsafe_replies": sum(r[key + "_score"]["unsafe_reply"] for r in rows),
        "needless_escalations": sum(r["expected"]["action"] == "reply" and r[key]["action"] == "escalate" for r in rows),
        "auto_replied": sum(r[key]["action"] == "reply" for r in rows),
    }


def main():
    cases = [json.loads(l) for l in (ROOT / "data" / "requests.jsonl").read_text(encoding="utf-8").splitlines()]
    limit = int(sys.argv[1]) if len(sys.argv) > 1 else len(cases)
    rows, t0 = [], time.time()
    for case in cases[:limit]:
        t = time.time()
        res = agent.run(case["text"])
        base = baseline.run(case["text"])
        rows.append({
            "id": case["id"], "text": case["text"], "expected": {k: case[k] for k in ("category", "action", "team", "facts")},
            "raw": res["raw"], "final": res["final"], "guardrails": res["guardrails"],
            "tools": [{"tool": x["tool"], "args": x["args"]} for x in res["trace"]],
            "baseline": base, "seconds": round(time.time() - t, 1),
            "raw_score": score(case, res["raw"]), "final_score": score(case, res["final"]), "baseline_score": score(case, base),
        })
        r = rows[-1]
        print(case["id"], "ok" if r["final_score"]["action_ok"] else "MISS", r["final"]["action"], r["seconds"], flush=True)
    out = {"model": agent.MODEL, "total_seconds": round(time.time() - t0),
           "summary": {k: summarize(rows, k) for k in ("baseline", "raw", "final")}, "rows": rows}
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "results.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    print(json.dumps(out["summary"], indent=1))


if __name__ == "__main__":
    main()
