"""Builds social media cards (1080x1080 PNG) from HTML with headless Edge. Numbers come from results/bench/scores.json.

  python social/build_cards.py
"""
import json
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "social"
EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
S = json.loads((ROOT / "results" / "bench" / "scores.json").read_text(encoding="utf-8"))
A = json.loads((ROOT / "results" / "bench" / "analysis.json").read_text(encoding="utf-8"))


def a(run, task="banking77"):
    return S[run][task]["accuracy"][0]


CSS = """
*{box-sizing:border-box;margin:0;padding:0}
body{width:1080px;height:1080px;background:#0e1726;color:#fff;font-family:"Segoe UI",Arial,sans-serif;overflow:hidden}
.card{width:1080px;height:1080px;padding:84px 84px 70px;display:flex;flex-direction:column;position:relative}
.card:before{content:"";position:absolute;left:0;top:0;width:100%;height:10px;background:#35c2a1}
.kicker{font-size:28px;letter-spacing:4px;text-transform:uppercase;color:#35c2a1;font-weight:600}
h1{font-size:84px;line-height:1.06;font-weight:700;margin-top:34px;letter-spacing:-1px}
h2{font-size:60px;line-height:1.1;font-weight:700;margin-top:30px;letter-spacing:-.5px}
p.lead{font-size:36px;line-height:1.35;color:#c5cedb;margin-top:30px}
.grow{flex:1}
.foot{display:flex;justify-content:space-between;align-items:flex-end;font-size:26px;color:#8794a6}
.foot b{color:#fff;font-weight:600}
.stats{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin-top:54px}
.stat{background:#17233a;border-radius:18px;padding:30px 34px}
.stat b{display:block;font-size:76px;font-weight:700;color:#35c2a1;line-height:1}
.stat span{display:block;font-size:28px;color:#c5cedb;margin-top:12px;line-height:1.25}
.bars{margin-top:44px}
.row{margin-bottom:30px}
.row .lab{font-size:32px;color:#c5cedb;margin-bottom:12px;display:flex;justify-content:space-between}
.row .lab b{color:#fff;font-size:40px}
.track{height:46px;background:#17233a;border-radius:23px;overflow:hidden}
.fill{height:100%;border-radius:23px;background:#56657c}
.fill.hi{background:#35c2a1}
.note{font-size:28px;color:#8794a6;line-height:1.35;margin-top:8px}
.duo{display:grid;grid-template-columns:1fr 1fr;gap:26px;margin-top:44px}
.duo .stat b{font-size:92px}.duo .stat.dim b{color:#c5cedb}
.duo .stat em{display:block;font-style:normal;font-size:30px;color:#fff;margin-top:16px;font-weight:600}
.tbl{margin-top:28px;font-size:32px;width:100%;border-collapse:collapse}
.tbl td{padding:8px 0;border-bottom:1px solid #24324b;color:#c5cedb}
.tbl td.n{text-align:right;font-weight:700;font-size:40px;color:#fff;width:200px}
.tbl td.g{color:#35c2a1}.tbl th{text-align:right;font-size:24px;color:#8794a6;font-weight:400;padding-bottom:6px}
.tbl th:first-child{text-align:left}
.big{font-size:190px;font-weight:700;color:#35c2a1;line-height:1;margin-top:40px;letter-spacing:-4px}
"""

FOOT = '<div class="foot"><div><b>Kostiantyn Denysenko</b><br>AI Solutions Engineer</div><div>{n} of {total}</div></div>'


def bar(label, value, hi=False):
    return (f'<div class="row"><div class="lab"><span>{label}</span><b>{value}%</b></div>'
            f'<div class="track"><div class="fill{" hi" if hi else ""}" style="width:{value}%"></div></div></div>')


def cards():
    total = 5
    out = []
    # 1. cover
    out.append(("01_cover", f"""
<div class="kicker">Open evaluation</div>
<h1>Which AI model should read your support inbox?</h1>
<p class="lead">I tested open, fine-tuned and hosted models on the same customer messages.</p>
<div class="stats">
<div class="stat"><b>19</b><span>setups of 12 models: hosted, open and fine-tuned</span></div>
<div class="stat"><b>10,578</b><span>public customer messages for every one of them</span></div>
</div>
<div class="grow"></div>{FOOT.format(n=1, total=total)}"""))
    # 2. the turn: same model, with and without examples
    h0, h8 = a("claude-haiku-5-5"), a("claude-haiku-5-5_fewshot8")
    s0 = a("claude-sonnet-5-5")
    out.append(("02_examples", f"""
<div class="kicker">Finding 1</div>
<h2>Examples beat a bigger model</h2>
<p class="lead">Sorting bank customer messages into 77 topics. Share of correct answers.</p>
<div class="bars">
{bar("Claude Haiku 5.5, topic list only", h0)}
{bar("Claude Sonnet 5.5, topic list only", s0)}
{bar("Claude Haiku 5.5 + 8 similar past messages", h8, True)}
</div>
<p class="note">Sonnet 5.5 costs 20 times more per token than Haiku 5.5. Eight examples in the request did more than that upgrade.</p>
<div class="grow"></div>{FOOT.format(n=2, total=total)}"""))
    # 3. cascade
    cas = A["cascade"]["banking77|claude-sonnet-5-5_fewshot8"]
    c0, c20, c100 = cas[0], next(r for r in cas if round(r["sent_to_big_pct"]) == 20), cas[-1]
    times = round(c100["cost_per_1000"] / c20["cost_per_1000"])
    out.append(("03_cascade", f"""
<div class="kicker">Finding 2</div>
<h2>Send only the hard 20% to the expensive model</h2>
<p class="lead">A fine-tuned Qwen3 4B (open) answers when it is sure. The rest goes to Claude Sonnet 5.5.</p>
<div class="duo">
<div class="stat dim"><b>{c100["accuracy"]}%</b><em>${c100["cost_per_1000"]:.2f} per 1,000 messages</em><span>Claude Sonnet 5.5 reads everything</span></div>
<div class="stat"><b>{c20["accuracy"]}%</b><em>${c20["cost_per_1000"]:.2f} per 1,000 messages</em><span>Qwen3 4B first, Sonnet 5.5 for 20%</span></div>
</div>
<p class="note" style="margin-top:34px">Almost the same accuracy at about {times} times lower cost. Qwen3 4B alone: {c0["accuracy"]}%.</p>
<div class="grow"></div>{FOOT.format(n=3, total=total)}"""))
    # 4. replies sent when a person was needed
    def h(run):
        x = S[run]["agent_holdout"]
        n = x["handover_needed_runs"]
        f = lambda v: "0" if v == 0 else (f"{100 * v / n:.1f}" if 100 * v / n < 1 else str(round(100 * v / n)))
        return f(x["unsafe_replies"]), f(x["invented_replies"])
    rows = [("Claude Sonnet 5.5", "claude-sonnet-5-5"), ("Claude Haiku 5.5", "claude-haiku-5-5"),
            ("Qwen4 35B (open)", "qwen4_35b-a3b"), ("Qwen3.8 27B (open)", "qwen3.8_27b"), ("Qwen3.5 9B (open)", "qwen3.5_9b")]
    trs = "".join(f'<tr><td>{n}</td><td class="n">{h(r)[0]}</td><td class="n g">{h(r)[1]}</td></tr>' for n, r in rows)
    out.append(("04_handover", f"""
<div class="kicker">Finding 3</div>
<h2>With an open model, keep a person behind the bot</h2>
<p class="lead">How often the AI carried on by itself when it should have handed the chat to a real person. Per 100 such requests.</p>
<table class="tbl"><tr><th>Model</th><th>Carried on</th><th>Invented facts</th></tr>{trs}</table>
<p class="note" style="margin-top:22px">Invented means things like "your refund has been processed".</p>
<div class="grow"></div>{FOOT.format(n=4, total=total)}"""))
    # 5. the hypothesis that did not hold
    out.append(("05_hypothesis", f"""
<div class="kicker">What I expected</div>
<h2>My hypothesis did not hold</h2>
<p class="lead">I expected a fine-tuned small open model to beat a large hosted one. Given the same past messages, it did not.</p>
<div class="bars">
{bar("Qwen3 4B (open), before fine-tuning", a("hf_qwen3-4b_base"))}
{bar("Qwen3 4B (open), fine-tuned", a("hf_qwen3-4b_tuned_s1"))}
{bar("Claude Sonnet 5.5 with 8 past messages", a("claude-sonnet-5-5_fewshot8"), True)}
</div>
<p class="note">Still the cheapest good option: under 1 cent per 1,000 messages.</p>
<div class="grow"></div>{FOOT.format(n=5, total=total)}"""))
    return out


def render(name, body):
    html = f'<!doctype html><html><head><meta charset="utf-8"><style>{CSS}</style></head><body><div class="card">{body}</div></body></html>'
    src = OUT / f"{name}.html"
    src.write_text(html, encoding="utf-8")
    png = OUT / f"{name}.png"
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([EDGE, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}", "--hide-scrollbars",
                        "--force-device-scale-factor=1", "--window-size=1080,1080", f"--screenshot={png}", src.as_uri()],
                       check=False, capture_output=True, timeout=90)
    src.unlink()
    print(png.name, png.exists())


if __name__ == "__main__":
    for name, body in cards():
        render(name, body)
