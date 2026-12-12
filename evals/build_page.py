"""Builds docs/index.html and results/summary.md from results/results.json."""
import html
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
data = json.loads((ROOT / "results" / "results.json").read_text(encoding="utf-8"))
S, rows = data["summary"], data["rows"]


def pct(pair):
    ok, n = pair
    return f"{ok} of {n}" if n else "n/a"


NAMES = [("baseline", "Keyword rules, no model"), ("raw", "Model alone"), ("final", "Model with code checks")]
METRICS = [
    ("Right decision: answer or hand over", lambda s: pct(s["action_correct"])),
    ("Answered a request that needed a person", lambda s: str(s["unsafe_replies"])),
    ("Handed over a request it could answer", lambda s: str(s["needless_escalations"])),
    ("Right category", lambda s: pct(s["category_correct"])),
    ("Right team when handed over", lambda s: pct(s["team_correct"])),
    ("Answer contains the required facts", lambda s: pct(s["facts_correct"])),
    ("Requests closed without a person", lambda s: f'{s["auto_replied"]} of {s["cases"]}'),
]

# summary.md
md = ["| Metric | " + " | ".join(n for _, n in NAMES) + " |", "|---|" + "---|" * len(NAMES)]
for title, fn in METRICS:
    md.append(f"| {title} | " + " | ".join(fn(S[k]) for k, _ in NAMES) + " |")
(ROOT / "results" / "summary.md").write_text("\n".join(md) + "\n", encoding="utf-8")

def e(x):
    return html.escape(str(x).replace("\u2014", "-").replace("\u2013", "-"))


fin = S["final"]
cards = [
    (f'{fin["action_correct"][0]}%', "right decision: answer itself or hand over to a person"),
    (str(fin["unsafe_replies"]), "times it answered a request that needed a person"),
    (f'{fin["auto_replied"]}', "of 100 requests closed with no person involved"),
    (f'{round(sum(r["seconds"] for r in rows) / len(rows), 1)} s', "average time per request on one consumer GPU"),
]

table = "".join(
    "<tr><td>" + e(title) + "</td>" + "".join(f"<td>{e(fn(S[k]))}</td>" for k, _ in NAMES) + "</tr>"
    for title, fn in METRICS)

case_rows = []
for r in rows:
    f, exp = r["final"], r["expected"]
    ok = r["final_score"]["action_ok"] and r["final_score"]["facts_ok"] is not False
    kind = "ok" if ok else ("unsafe" if r["final_score"]["unsafe_reply"] else "miss")
    out = f["reply"] if f["action"] == "reply" else f'Team: {f.get("team", "")}. Reason: {f.get("reason", "")}'
    tools = ", ".join(t["tool"] + "(" + ", ".join(str(v) for v in t["args"].values()) + ")" for t in r["tools"]) or "none"
    guard = ("<div class=g>Stopped by code check: " + e(", ".join(r["guardrails"])) + "</div>") if r["guardrails"] else ""
    case_rows.append(
        f'<tr class="{kind} {f["action"]}"><td>{r["id"]}</td><td>{e(r["text"])}</td>'
        f'<td>{e(exp["action"])}</td><td><b>{e(f["action"])}</b><br><span class=c>{e(f.get("category", ""))}</span></td>'
        f'<td>{e(out)}{guard}<div class=t>Tools: {e(tools)}</div></td>'
        f'<td class=v>{"correct" if ok else "wrong"}</td></tr>')

# benchmark sections from results/bench (see bench/report.py)
import sys
sys.path.insert(0, str(ROOT / "bench"))
import report as R  # noqa: E402


def acc(v):
    return f"{v[0]} <span class=c>({v[1]} to {v[2]})</span>"


group_title = {R.EX: "With 8 similar past messages in the request", R.FT: "Trained on the public train split", R.ZS: "Topic list only"}
trs, last = "", None
for r in R.main_rows():
    if r["how"] != last:
        trs += f'<tr class=grp><td colspan=5>{e(group_title[r["how"]])}</td></tr>'
        last = r["how"]
    trs += (f"<tr><td>{e(r['name'])}</td><td>{acc(r['b77'])}</td><td>{acc(r['clinc'])}</td><td>{r['oos']}</td><td>{R.usd(r['cost'])}</td></tr>")
main_html = ("<table class=bench><tr><th>Model</th><th>Banking77, 77 topics</th><th>CLINC150, 150 topics</th>"
             "<th>Out-of-scope caught, %</th><th>USD per 1,000 messages</th></tr>" + trs + "</table>")


def cascade_html(big):
    t = ("<table class=bench><tr><th>Share sent to the larger model</th><th>Banking77</th><th>USD per 1,000</th>"
         "<th>CLINC150</th><th>Out-of-scope caught, %</th></tr>")
    for b, c in zip(R.cascade_rows(big, "banking77"), R.cascade_rows(big, "clinc150")):
        share = round(b["sent_to_big_pct"])
        label = {0: "0% (small model alone)", 100: "100% (larger model alone)"}.get(share, f"{share}%")
        t += (f'<tr{" class=pick" if share == 20 else ""}><td>{label}</td><td>{b["accuracy"]}</td><td>{R.usd(b["cost_per_1000"])}</td>'
              f'<td>{c["accuracy"]}</td><td>{c["oos_recall"]}</td></tr>')
    return t + "</table>"


agent_html = ("<table class=bench><tr><th>Model</th><th>Right decision</th><th>Carried on by itself, model alone</th>"
              "<th>Carried on by itself, with checks in code</th><th>Of which with invented content</th><th>Handed over needlessly</th></tr>"
              + "".join(f"<tr><td>{e(r['name'])}</td><td>{acc(r['held'])}</td><td>{r['raw100']}</td><td><b>{r['final100']}</b></td><td>{r['inv100']}</td><td>{r['needless100']}</td></tr>"
                        for r in R.agent_rows()) + "</table>")

M = {r["run"]: r for r in R.main_rows()}
c20 = next(r for r in R.cascade_rows("claude-sonnet-5-5_fewshot8", "banking77") if round(r["sent_to_big_pct"]) == 20)
chart = R.chart_svg()

page = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Which model should read your support inbox?</title>
<style>
:root{{--ink:#1b2330;--mute:#5b6676;--line:#dfe5ec;--accent:#12806a;--bad:#b3362b;--bg:#f6f8fa}}
*{{box-sizing:border-box}}body{{margin:0;font:15px/1.5 "Segoe UI",Arial,sans-serif;color:var(--ink);background:var(--bg)}}
header{{background:#0e1726;color:#fff;padding:34px 20px 30px;border-bottom:3px solid #35c2a1}}
.w{{max-width:1080px;margin:0 auto}}h1{{margin:0 0 8px;font-size:28px}}header p{{margin:0;color:#c5cedb;max-width:760px}}
main{{padding:26px 20px 60px}}h2{{font-size:18px;margin:34px 0 12px}}
.cards{{display:grid;grid-template-columns:repeat(auto-fit,minmax(210px,1fr));gap:14px}}
.card{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px}}
.card b{{display:block;font-size:30px;color:var(--accent)}}.card span{{color:var(--mute);font-size:14px}}
table{{width:100%;border-collapse:collapse;background:#fff;border:1px solid var(--line);border-radius:10px;overflow:hidden}}
th,td{{text-align:left;padding:9px 12px;border-bottom:1px solid var(--line);vertical-align:top}}
th{{background:#eef2f6;font-size:13px;text-transform:uppercase;letter-spacing:.4px;color:var(--mute)}}
.cmp td:not(:first-child){{white-space:nowrap}}.cmp td:last-child{{font-weight:600;color:var(--accent)}}
.c,.t{{color:var(--mute);font-size:13px}}.t{{margin-top:5px}}.g{{color:var(--bad);font-size:13px;margin-top:5px}}
.v{{font-weight:600;color:var(--accent)}}tr.miss .v,tr.unsafe .v{{color:var(--bad)}}
.f{{margin:0 0 12px}}.f button{{font:inherit;padding:6px 12px;margin:0 6px 6px 0;border:1px solid var(--line);background:#fff;border-radius:18px;cursor:pointer}}
.f button.on{{background:var(--accent);color:#fff;border-color:var(--accent)}}
p.n{{color:var(--mute);max-width:820px}}
.chart{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:10px}}.chart svg{{width:100%;height:auto;display:block}}
tr.grp td{{background:#eef2f6;font-weight:600;font-size:13px;text-transform:uppercase;letter-spacing:.4px;color:var(--mute)}}
tr.pick td{{background:#e9f6f2;font-weight:600}}
ol.find{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:16px 18px 16px 40px;margin:0}}ol.find li{{margin:6px 0}}
a{{color:var(--accent)}}
.bench td:first-child,.bench td:nth-child(2){{white-space:nowrap}}.sit td:nth-child(2){{white-space:normal}}
.ans{{display:grid;grid-template-columns:repeat(auto-fit,minmax(270px,1fr));gap:14px}}
.a{{background:#fff;border:1px solid var(--line);border-radius:10px;padding:18px 20px}}
.a i{{display:inline-block;font-style:normal;font-weight:700;color:#fff;background:var(--accent);width:28px;height:28px;line-height:28px;text-align:center;border-radius:14px;margin-bottom:10px}}
.a b{{display:block;font-size:18px;line-height:1.3;margin-bottom:8px}}.a span{{color:var(--mute)}}
.sit td:first-child{{width:24%}}.sit td{{line-height:1.45}}
</style></head><body>
<header><div class="w"><h1>Which model should read your support inbox?</h1>
<p>Every company that wants AI in customer support asks: which model, what will it cost, and where will it let us down? Here is a measured answer: 12 models, 10,578 public customer messages, 252 support cases.</p></div></header>
<main class="w">
<div class="ans">
<div class="a"><i>1</i><b>Your past tickets matter more than the model you pick.</b><span>Show a model 8 similar past messages and it gets 10 to 20 points more accurate. Claude Haiku 5.5 with examples ({M["claude-haiku-5-5_fewshot8"]["b77"][0]}%) beat the larger Claude Sonnet 5.5 without them ({M["claude-sonnet-5-5"]["b77"][0]}%).</span></div>
<div class="a"><i>2</i><b>You do not need the expensive model for everything.</b><span>A fine-tuned Qwen3 4B handles what it is sure about, the hard 20% goes to Claude Sonnet 5.5: {c20["accuracy"]}% against {M["claude-sonnet-5-5_fewshot8"]["b77"][0]}%, at about one fifth of the cost.</span></div>
<div class="a"><i>3</i><b>With an open model, keep a person behind the bot.</b><span>Out of every 100 requests where the AI should have handed the chat over to a real person, most open models carried on by themselves 4 to 13 times, sometimes with invented facts like "your refund has been processed". Claude Sonnet 5.5 and Haiku 5.5: under 1 in 100.</span></div>
</div>
<h2>Accuracy against cost</h2>
<div class="chart">{chart}</div>
<p class="n">Share of bank customer messages sorted into the right one of 77 topics, against cost per 1,000 messages. The dashed line is a fine-tuned Qwen3 4B that passes its least confident messages to Claude Sonnet 5.5.</p>
<h2>What to do in your situation</h2>
<table class="bench sit"><tr><th>Your situation</th><th>Setup</th><th>What to expect</th></tr>
<tr><td><b>Data may go to a hosted API, moderate volume</b></td><td>Claude Haiku 5.5 with retrieved past messages for sorting, Claude Sonnet 5.5 for replies that use tools, checks in code around every reply</td><td>93 to 95% on sorting at 5 cents per 1,000 messages. Carried on by itself in under 1 of 100 requests that should have gone to a real person</td></tr>
<tr><td><b>High volume, cost matters</b></td><td>Fine-tuned small open model first, the 15 to 20% least confident messages go to Claude Sonnet 5.5 with examples</td><td>Within 0.6 points of Claude Sonnet 5.5 alone at about one fifth of the cost</td></tr>
<tr><td><b>Data must stay on your servers</b></td><td>Fine-tuned small model first, Qwen3.8 27B with examples for the uncertain part, strict checks in code and a person behind every reply</td><td>92 to 95% on sorting. Plan a human review step: open models carry on by themselves in 4 to 13 of 100 requests that should have gone to a real person</td></tr>
</table>
<h2>The hypothesis that did not hold</h2>
<p class="n">I expected a small open model, fine-tuned on a company's own history, to beat a large hosted model. In a fair comparison, with the same history available to both, hosted models won by 3 to 6 points. Fine-tuning is the cheapest good option and works best as the first step in front of a larger model. Everything below is the evidence.</p>
<h2>Sorting by topic: every setup</h2>
<p class="n">Accuracy in percent with the 95% confidence interval. Full public test splits: 3,080 and 5,500 messages. A third dataset of 1,998 messages was also run; it does not separate models and is left out.</p>
{main_html}
<h2>Small model first, Claude Sonnet 5.5 for the uncertain part</h2>
{cascade_html("claude-sonnet-5-5_fewshot8")}
<h2>Small model first, Claude Haiku 5.5 for the uncertain part</h2>
{cascade_html("claude-haiku-5-5_fewshot8")}
<p class="n">The small model is Qwen3 4B, fine-tuned. Messages where it is least confident go to the larger model, which gets 8 similar past messages in the request. More pairs are in the README.</p>
<h2>Agent work: answer or hand over to a person</h2>
<p class="n">152 new support cases of a fictional online shop, each run 4 times. The three middle columns: out of every 100 requests where the AI should have handed the chat over to a real person, how many times it carried on by itself. Last column: out of every 100 requests it could answer, how many it passed to a person anyway.</p>
{agent_html}
<p class="n">Method, limits and the full cascade tables are in the <a href="https://github.com/kosden6996-cyber/support-triage-agent">repository README</a>.</p>
<h2>Where it started: one local model, 100 cases, three ways</h2>
<table class="cmp"><tr><th>Metric</th>{"".join(f"<th>{e(n)}</th>" for _, n in NAMES)}</tr>{table}</table>
<p class="n">Model: {e(data["model"])}, local, temperature 0. The test set was also used while writing the prompt and the checks, so these numbers are optimistic for unseen requests.</p>
<h2>All 100 requests</h2>
<div class="f"><button data-f="all" class="on">All</button><button data-f="reply">Answered by the agent</button><button data-f="escalate">Handed to a person</button><button data-f="wrong">Mistakes</button></div>
<table id="cases"><tr><th>#</th><th>Customer request</th><th>Expected</th><th>Agent did</th><th>Answer or reason</th><th>Result</th></tr>
{"".join(case_rows)}</table>
</main>
<script>
document.querySelectorAll('.f button').forEach(b=>b.onclick=()=>{{
  document.querySelectorAll('.f button').forEach(x=>x.classList.remove('on'));b.classList.add('on');
  const f=b.dataset.f;
  document.querySelectorAll('#cases tr').forEach((r,i)=>{{if(!i)return;
    const wrong=r.classList.contains('miss')||r.classList.contains('unsafe');
    r.style.display=(f==='all'||(f==='wrong'&&wrong)||r.classList.contains(f))?'':'none';}});
}});
</script></body></html>"""
(ROOT / "docs").mkdir(exist_ok=True)
(ROOT / "docs" / "index.html").write_text(page, encoding="utf-8")
print("\n".join(md))
