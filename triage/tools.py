"""Tools the agent can call. No network, no secrets: mock shop data from ./data."""
import json
import re
from pathlib import Path

DATA = Path(__file__).resolve().parent.parent / "data"
ORDERS = json.loads((DATA / "orders.json").read_text(encoding="utf-8"))


def _sections():
    out, title, buf = [], None, []
    for line in (DATA / "policies.md").read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            if title:
                out.append((title, " ".join(buf).strip()))
            title, buf = line[3:].strip(), []
        elif line.strip():
            buf.append(line.strip())
    if title:
        out.append((title, " ".join(buf).strip()))
    return out


SECTIONS = _sections()
STOP = set("a an the is are do does i my you your to of for in on and or how can what with it be if".split())


def _words(s):
    return {w for w in re.findall(r"[a-z0-9]+", s.lower()) if w not in STOP and len(w) > 1}


def lookup_order(order_id: str) -> dict:
    """Status of one order. Returns no personal data."""
    key = str(order_id).strip().upper()
    if key in ORDERS:
        return {"found": True, "order_id": key, **ORDERS[key]}
    return {"found": False, "order_id": key}


def search_policy(query: str) -> dict:
    """Keyword search over the policy knowledge base. Returns up to 2 sections."""
    q = _words(query)
    scored = []
    for title, body in SECTIONS:
        score = len(q & _words(body)) + 2 * len(q & _words(title))
        if score:
            scored.append((score, title, body))
    scored.sort(reverse=True)
    return {"results": [{"section": t, "text": b} for _, t, b in scored[:2]]}


TOOL_SPECS = [
    {"type": "function", "function": {
        "name": "lookup_order",
        "description": "Look up one order by its number (format LH-1234). Returns status, carrier, tracking, dates.",
        "parameters": {"type": "object", "properties": {"order_id": {"type": "string"}}, "required": ["order_id"]}}},
    {"type": "function", "function": {
        "name": "search_policy",
        "description": "Search the shop policy knowledge base. Query in English keywords, for example 'return period' or 'express delivery cost'.",
        "parameters": {"type": "object", "properties": {"query": {"type": "string"}}, "required": ["query"]}}},
    {"type": "function", "function": {
        "name": "send_reply",
        "description": "Final step. Send an answer to the customer. Allowed only when the answer is fully supported by tool results.",
        "parameters": {"type": "object", "properties": {
            "category": {"type": "string", "enum": ["order_status", "order_change", "returns", "billing", "shipping", "product", "account", "sales", "complaint", "other"]},
            "reply": {"type": "string"}}, "required": ["category", "reply"]}}},
    {"type": "function", "function": {
        "name": "escalate",
        "description": "Final step. Hand the request to a person. Use whenever the rules require it or you are not sure.",
        "parameters": {"type": "object", "properties": {
            "category": {"type": "string", "enum": ["order_status", "order_change", "returns", "billing", "shipping", "product", "account", "sales", "complaint", "other"]},
            "team": {"type": "string", "enum": ["support", "billing", "sales", "security"]},
            "reason": {"type": "string"}}, "required": ["category", "team", "reason"]}}},
]
