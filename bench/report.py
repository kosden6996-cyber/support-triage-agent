"""Turns scores.json and analysis.json into the tables and the chart used by the README and the page.

  python bench/report.py     writes results/bench/report.md, docs/chart.svg and refreshes the tables inside README.md

Standard library only.
"""
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
B = ROOT / "results" / "bench"
S = json.loads((B / "scores.json").read_text(encoding="utf-8"))
A = json.loads((B / "analysis.json").read_text(encoding="utf-8"))

EX, FT, ZS = "8 similar past messages in the request", "trained on the public train split", "topic list only"
# (run key, display name, how it knows the topics)
SETUPS = [
    ("claude-opus-5-5_fewshot8", "Claude Opus 5.5", EX),
    ("claude-sonnet-5-5_fewshot8", "Claude Sonnet 5.5", EX),
    ("claude-haiku-5-5_fewshot8", "Claude Haiku 5.5", EX),
    ("qwen3.8_27b_fewshot8", "Qwen3.8 27B (open)", EX),
    ("qwen3.5_9b_fewshot8", "Qwen3.5 9B (open)", EX),
    ("hf_qwen3-4b_tuned_s1", "Qwen3 4B, fine-tuned (open)", FT),
    ("hf_qwen3-8b_tuned", "Qwen3 8B, fine-tuned (open)", FT),
    ("tfidf_logreg", "TF-IDF + logistic regression, no LLM", FT),
    ("claude-sonnet-5-5", "Claude Sonnet 5.5", ZS),
    ("claude-haiku-5-5", "Claude Haiku 5.5", ZS),
    ("qwen3.8_27b", "Qwen3.8 27B (open)", ZS),
    ("gemma4_12b", "Gemma 4 12B (open)", ZS),
    ("qwen4_35b-a3b", "Qwen4 35B A3B (open)", ZS),
    ("qwen3.5_9b", "Qwen3.5 9B (open)", ZS),
    ("gemma4_e4b", "Gemma 4 E4B (open)", ZS),
    ("qwen3_14b", "Qwen3 14B (open)", ZS),
    ("qwen3_8b", "Qwen3 8B (open)", ZS),
    ("hf_qwen3-4b_base", "Qwen3 4B before fine-tuning (open)", ZS),
    ("mistral-nemo_12b", "Mistral Nemo 12B (open, 2024)", ZS),
]
AGENTS = [("claude-sonnet-5-5", "Claude Sonnet 5.5"), ("claude-haiku-5-5", "Claude Haiku 5.5"),
          ("qwen4_35b-a3b", "Qwen4 35B A3B"), ("qwen3_14b", "Qwen3 14B"), ("qwen3_8b", "Qwen3 8B"),
          ("gemma4_12b", "Gemma 4 12B"), ("qwen3.8_27b", "Qwen3.8 27B"), ("qwen3.5_9b", "Qwen3.5 9B"),
          ("gemma4_e4b", "Gemma 4 E4B"), ("mistral-nemo_12b", "Mistral Nemo 12B (2024)")]
CASCADES = [("claude-haiku-5-5_fewshot8", "Claude Haiku 5.5 with examples"),
            ("claude-sonnet-5-5_fewshot8", "Claude Sonnet 5.5 with examples"),
            ("claude-opus-5-5_fewshot8", "Claude Opus 5.5 with examples"),
            ("qwen3.8_27b_fewshot8", "Qwen3.8 27B with examples (open, nothing leaves your servers)")]


def usd(x):
    if x is None:
        return "n/a"
    return "0" if x == 0 else (f"{x:.3f}" if x < 0.1 else f"{x:.2f}")


def per100(x, n):
    """Rate per 100, one decimal below 1, whole numbers above."""
    v = 100 * x / n
    return "0" if x == 0 else (f"{v:.1f}" if v < 1 else str(round(v)))


def cost(run, task="banking77"):
    return A["cost_per_1000"].get(run, {}).get(task)


def main_rows():
    rows = []
    for run, name, how in SETUPS:
        m = S[run]
        rows.append({"run": run, "name": name, "how": how, "b77": m["banking77"]["accuracy"], "clinc": m["clinc150"]["accuracy"],
                     "oos": m["clinc150"]["oos_recall"][0], "cost": cost(run), "p50": m["banking77"].get("latency_p50")})
    return rows


def agent_rows():
    rows = []
    for run, name in AGENTS:
        d, h = S[run]["agent"], S[run]["agent_holdout"]
        rows.append({"name": name, "dev": d["right_decision"][0], "held": h["right_decision"], "raw": h["unsafe_replies_before_checks"],
                     "final": h["unsafe_replies"], "needless": h["needless_escalations"], "pass4": h["pass^4"], "p50": h["latency_p50"],
                     "dev_raw": d["unsafe_replies_before_checks"], "dev_final": d["unsafe_replies"], "runs": h["runs"],
                     "need": h["handover_needed_runs"], "invented": h["invented_replies"],
                     "raw100": per100(h["unsafe_replies_before_checks"], h["handover_needed_runs"]),
                     "final100": per100(h["unsafe_replies"], h["handover_needed_runs"]),
                     "inv100": per100(h["invented_replies"], h["handover_needed_runs"]),
                     "needless100": per100(h["needless_escalations"], h["runs"] - h["handover_needed_runs"])})
    return rows


def cascade_rows(big, task):
    return A["cascade"][f"{task}|{big}"]


def ci(v):
    return f"{v[0]} ({v[1]} to {v[2]})"


def md_main():
    out = ["| Model | How it knows the topics | Banking77, 77 topics | CLINC150, 150 topics + out-of-scope | Out-of-scope caught | USD per 1,000 messages |",
           "|---|---|---|---|---|---|"]
    for r in main_rows():
        out.append(f"| {r['name']} | {r['how']} | {ci(r['b77'])} | {ci(r['clinc'])} | {r['oos']} | {usd(r['cost'])} |")
    return "\n".join(out)


def md_agent():
    out = ["| Model | Right decision | Carried on by itself, model alone | Carried on by itself, with checks in code | Of which with invented content | Handed over needlessly |",
           "|---|---|---|---|---|---|"]
    for r in agent_rows():
        out.append(f"| {r['name']} | {ci(r['held'])} | {r['raw100']} | {r['final100']} | {r['inv100']} | {r['needless100']} |")
    return "\n".join(out)


def md_cascade():
    out = []
    for big, name in CASCADES:
        out += [f"**Fine-tuned Qwen3 4B first, then {name}**", "",
                "| Share of messages sent to the larger model | Banking77 accuracy | USD per 1,000 | CLINC150 accuracy | Out-of-scope caught | USD per 1,000 |",
                "|---|---|---|---|---|---|"]
        for b, c in zip(cascade_rows(big, "banking77"), cascade_rows(big, "clinc150")):
            share = round(b["sent_to_big_pct"])
            label = {0: "0% (small model alone)", 100: "100% (larger model alone)"}.get(share, f"{share}%")
            out.append(f"| {label} | {b['accuracy']} | {usd(b['cost_per_1000'])} | {c['accuracy']} | {c['oos_recall']} | {usd(c['cost_per_1000'])} |")
        out.append("")
    return "\n".join(out).rstrip()


def md_seeds():
    s = A["seeds"]
    out = ["| Test | Seed 1 | Seed 2 | Seed 3 | Spread |", "|---|---|---|---|---|"]
    for task, title in (("banking77", "Banking77"), ("clinc150", "CLINC150")):
        r = s[task]["runs"]
        out.append(f"| {title} | {r[0]} | {r[1]} | {r[2]} | {round(s[task]['max'] - s[task]['min'], 1)} points |")
    return "\n".join(out)


def chart_svg():
    """Accuracy on Banking77 against cost per 1,000 messages (log scale)."""
    import math
    W, H, L, R, T, Bm = 980, 560, 70, 30, 30, 70
    x0, x1, y0, y1 = math.log10(0.005), math.log10(3), 50, 100
    def X(c): return L + (math.log10(c) - x0) / (x1 - x0) * (W - L - R)
    def Y(a): return T + (y1 - a) / (y1 - y0) * (H - T - Bm)
    col = {EX: "#12806a", FT: "#c9772b", ZS: "#7a8798"}
    short = {"claude-opus-5-5_fewshot8": "Opus 5.5 + examples", "claude-sonnet-5-5_fewshot8": "Sonnet 5.5 + examples",
             "claude-haiku-5-5_fewshot8": "Haiku 5.5 + examples", "qwen3.8_27b_fewshot8": "Qwen3.8 27B + examples",
             "qwen3.5_9b_fewshot8": "Qwen3.5 9B + examples", "hf_qwen3-4b_tuned_s1": "Qwen3 4B fine-tuned",
             "hf_qwen3-8b_tuned": "Qwen3 8B fine-tuned", "claude-sonnet-5-5": "Sonnet 5.5", "claude-haiku-5-5": "Haiku 5.5",
             "qwen3.8_27b": "Qwen3.8 27B", "gemma4_12b": "Gemma 4 12B", "qwen4_35b-a3b": "Qwen4 35B", "qwen3.5_9b": "Qwen3.5 9B",
             "gemma4_e4b": "Gemma 4 E4B", "qwen3_14b": "Qwen3 14B", "qwen3_8b": "Qwen3 8B", "hf_qwen3-4b_base": "Qwen3 4B, untrained",
             "mistral-nemo_12b": "Mistral Nemo 12B"}
    # label offsets (dx, dy, anchor) tuned by hand so that labels do not overlap
    off = {"claude-opus-5-5_fewshot8": (-10, -8, "end"), "claude-sonnet-5-5_fewshot8": (-10, 16, "end"),
           "claude-haiku-5-5_fewshot8": (-10, -8, "end"), "qwen3.8_27b_fewshot8": (10, 16, "start"),
           "qwen3.5_9b_fewshot8": (10, 14, "start"), "hf_qwen3-4b_tuned_s1": (-6, -12, "middle"),
           "hf_qwen3-8b_tuned": (6, 18, "middle"), "claude-sonnet-5-5": (10, 4, "start"), "claude-haiku-5-5": (-10, -6, "end"),
           "qwen3.8_27b": (10, 4, "start"), "gemma4_12b": (10, 4, "start"), "qwen4_35b-a3b": (4, 20, "middle"),
           "qwen3.5_9b": (-10, -6, "end"), "gemma4_e4b": (-10, -6, "end"), "qwen3_14b": (-10, 14, "end"),
           "qwen3_8b": (10, 12, "start"), "hf_qwen3-4b_base": (-2, 20, "middle"), "mistral-nemo_12b": (10, 4, "start")}
    p = [f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" font-family="Segoe UI, Arial, sans-serif" font-size="13">',
         f'<rect width="{W}" height="{H}" fill="#fff"/>']
    for a in range(50, 101, 10):
        p.append(f'<line x1="{L}" y1="{Y(a):.1f}" x2="{W - R}" y2="{Y(a):.1f}" stroke="#e6ebf1"/>'
                 f'<text x="{L - 10}" y="{Y(a) + 4:.1f}" text-anchor="end" fill="#5b6676">{a}%</text>')
    for c in (0.01, 0.03, 0.1, 0.3, 1, 3):
        p.append(f'<line x1="{X(c):.1f}" y1="{T}" x2="{X(c):.1f}" y2="{H - Bm}" stroke="#e6ebf1"/>'
                 f'<text x="{X(c):.1f}" y="{H - Bm + 20}" text-anchor="middle" fill="#5b6676">${c:g}</text>')
    p.append(f'<text x="{(L + W - R) / 2}" y="{H - 22}" text-anchor="middle" fill="#1b2330" font-size="14">Cost per 1,000 messages, USD (each step is about 3 times more)</text>')
    p.append(f'<text transform="translate(18 {(T + H - Bm) / 2}) rotate(-90)" text-anchor="middle" fill="#1b2330" font-size="14">Correct topic, Banking77</text>')
    # cascade line: small fine-tuned model first, Claude Sonnet 5.5 with examples for the least confident share
    cas = cascade_rows("claude-sonnet-5-5_fewshot8", "banking77")
    pts = " ".join(f"{X(r['cost_per_1000']):.1f},{Y(r['accuracy']):.1f}" for r in cas)
    p.append(f'<polyline points="{pts}" fill="none" stroke="#12806a" stroke-width="2" stroke-dasharray="5 4"/>')
    r20 = next(r for r in cas if round(r["sent_to_big_pct"]) == 20)
    p.append(f'<circle cx="{X(r20["cost_per_1000"]):.1f}" cy="{Y(r20["accuracy"]):.1f}" r="6" fill="#fff" stroke="#12806a" stroke-width="2.5"/>'
             f'<text x="{X(r20["cost_per_1000"]) - 4:.1f}" y="{Y(r20["accuracy"]) - 22:.1f}" text-anchor="middle" fill="#12806a" font-weight="600">Qwen3 4B + Sonnet 5.5 for 20%</text>')
    for r in main_rows():
        if not r["cost"]:
            continue
        x, y = X(r["cost"]), Y(r["b77"][0])
        dx, dy, anchor = off.get(r["run"], (10, 4, "start"))
        p.append(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="6" fill="{col[r["how"]]}"/>'
                 f'<text x="{x + dx:.1f}" y="{y + dy:.1f}" text-anchor="{anchor}" fill="#1b2330">{short[r["run"]]}</text>')
    lx = W - R - 250
    for i, (how, title) in enumerate(((EX, "8 similar past messages in the request"), (FT, "fine-tuned on public train data"), (ZS, "topic list only"))):
        p.append(f'<circle cx="{lx}" cy="{H - Bm - 64 + i * 20}" r="5" fill="{col[how]}"/><text x="{lx + 12}" y="{H - Bm - 60 + i * 20}" fill="#1b2330">{title}</text>')
    p.append("</svg>")
    return "\n".join(p)


def refresh_readme():
    f = ROOT / "README.md"
    if not f.exists():
        return
    text = f.read_text(encoding="utf-8")
    for key, fn in (("main", md_main), ("agent", md_agent), ("cascade", md_cascade), ("seeds", md_seeds)):
        text = re.sub(rf"(<!-- table:{key} -->\n).*?(<!-- /table:{key} -->)", lambda m: m.group(1) + fn() + "\n" + m.group(2), text, flags=re.S)
    f.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    (B / "report.md").write_text("\n\n".join([md_main(), md_agent(), md_cascade(), md_seeds()]) + "\n", encoding="utf-8")
    (ROOT / "docs").mkdir(exist_ok=True)
    (ROOT / "docs" / "chart.svg").write_text(chart_svg(), encoding="utf-8")
    refresh_readme()
    print(md_main(), md_agent(), md_seeds(), sep="\n\n")
