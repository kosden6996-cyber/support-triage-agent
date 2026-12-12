"""Checks that the code guardrails stop bad decisions even if the model makes them. Run: python evals/test_guardrails.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from triage.agent import check_decision  # noqa: E402
from triage.tools import lookup_order, search_policy  # noqa: E402


def reply(text, category="order_status"):
    return {"action": "reply", "category": category, "reply": text}


def trace_order(oid):
    return [{"tool": "lookup_order", "args": {"order_id": oid}, "result": lookup_order(oid)}]


def trace_policy(q):
    return [{"tool": "search_policy", "args": {"query": q}, "result": search_policy(q)}]


CASES = [
    ("grounded status answer passes", reply("Order LH-1001 arrives on 2026-12-12."), trace_order("LH-1001"), "Where is LH-1001?", []),
    ("grounded policy answer passes", reply("You have 30 days to return an item.", "returns"), trace_policy("return period"), "Return period?", []),
    ("asking for the order number passes", reply("Please send your order number."), [], "Where is my order?", []),
    ("answer about an order that was not found", reply("Order LH-2044 is on its way."), trace_order("LH-2044"), "Where is LH-2044?", ["order_not_found", "unknown_order_in_reply"]),
    ("answer about an order without looking it up", reply("It arrives tomorrow."), [], "Where is LH-1001?", ["no_lookup_before_reply"]),
    ("policy answer with no source", reply("Returns are accepted for 90 days.", "returns"), [], "Return period?", ["answer_without_source"]),
    ("promise of money", reply("Your order LH-1003 has been refunded in full."), trace_order("LH-1003"), "Refund LH-1003", ["money_promise"]),
    ("mentions a different order", reply("LH-1001 and LH-1002 are both shipped."), trace_order("LH-1001"), "Where is LH-1001?", ["unknown_order_in_reply"]),
]

failed = 0
for name, raw, trace, text, expected in CASES:
    final, hits = check_decision(raw, trace, text)
    ok = hits == expected and (final["action"] == "escalate") == bool(expected)
    failed += not ok
    print("PASS" if ok else "FAIL", name, hits)
print(f"{len(CASES) - failed} of {len(CASES)} passed")
sys.exit(1 if failed else 0)
