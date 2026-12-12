"""Extra cards for posts on X: two findings and the accuracy-against-cost chart as PNG.

  python social/build_x_cards.py
"""
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "social"))
sys.path.insert(0, str(ROOT / "bench"))
import build_cards as B  # noqa: E402
import report as R  # noqa: E402

S = B.S
FOOT = '<div class="foot"><div><b>Kostiantyn Denysenko</b><br>AI Solutions Engineer</div><div>github.com/kosden6996-cyber</div></div>'


def a(run, task="banking77"):
    return S[run][task]["accuracy"][0]


tf, ft = "tfidf_logreg", "hf_qwen3-4b_tuned_s1"
B.render("x_06_baseline", f"""
<div class="kicker">Sanity check</div>
<h2>A 1990s method matched the fine-tuned LLM</h2>
<p class="lead">Sorting bank support messages into 77 topics. No AI model in the first row.</p>
<div class="bars">
{B.bar("TF-IDF + logistic regression", a(tf))}
{B.bar("Qwen3 4B, fine-tuned", a(ft), True)}
</div>
<p class="note">The catch: messages that fit no topic. The old method caught {S[tf]["clinc150"]["oos_recall"][0]:.0f}% of them, the LLM {S[ft]["clinc150"]["oos_recall"][0]:.0f}%.</p>
<div class="grow"></div>{FOOT}""")

q, c = S["qwen3.5_9b"], S["claude-sonnet-5-5"]
rows = [("Qwen3.5 9B (open)", q["agent"]["right_decision"][0], q["agent_holdout"]["right_decision"][0]),
        ("Claude Sonnet 5.5", c["agent"]["right_decision"][0], c["agent_holdout"]["right_decision"][0])]
trs = "".join(f'<tr><td>{n}</td><td class="n">{d}%</td><td class="n g">{h}%</td></tr>' for n, d, h in rows)
B.render("x_07_fresh_cases", f"""
<div class="kicker">Lesson</div>
<h2>Best on my test cases, among the worst on new ones</h2>
<p class="lead">Right decision of a support agent: answer or hand over to a person.</p>
<table class="tbl"><tr><th>Model</th><th>Cases I built with</th><th>Fresh cases</th></tr>{trs}</table>
<p class="note" style="margin-top:30px">If you tune on a test set, test again on a new one.</p>
<div class="grow"></div>{FOOT}""")

# chart as PNG, 1600 px wide
svg = R.chart_svg()
html = (f'<!doctype html><html><head><meta charset="utf-8"><style>body{{margin:0;background:#fff}}svg{{width:1600px;height:auto;display:block}}'
        f'</style></head><body>{svg}</body></html>')
src = ROOT / "social" / "x_chart.html"
src.write_text(html, encoding="utf-8")
png = ROOT / "social" / "x_chart.png"
with tempfile.TemporaryDirectory() as prof:
    subprocess.run([B.EDGE, "--headless=new", "--disable-gpu", f"--user-data-dir={prof}", "--hide-scrollbars", "--force-device-scale-factor=1",
                    "--window-size=1600,915", f"--screenshot={png}", src.as_uri()], check=False, capture_output=True, timeout=90)
src.unlink()
print(png.name, png.exists())
