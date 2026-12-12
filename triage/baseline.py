"""Keyword baseline with no model. It shows what plain rules can and cannot do."""
import re

from .tools import lookup_order

RULES = [
    ("sales", r"wholesale|volume discount|quote|trade program|partnership|\b\d{2,} (identical |desk |bedside )?(lamps|rugs|chairs)"),
    ("account", r"password|hasł|log(ged)? in|my account|email on my account|personal data"),
    ("billing", r"charged|charge |invoice|paypal|blik|payment|pay |promo|pobrano|money left"),
    ("order_change", r"cancel order|change (it|delivery|the colour)|wrong address|add another"),
    ("returns", r"return|refund|broken|crack|wrong item|warranty|money back|exchange|zwróci"),
    ("complaint", r"worst|rude|lawyer|disappointed|manager"),
    ("shipping", r"shipping|deliver to|ship to|express|standard delivery"),
    ("order_status", r"where is|status|tracking|arrive|delivered|shipped|courier|parcel|kiedy dotrze|LH-\d{4}|order number"),
    ("product", r"lamp|bulb|gift card|candle|shelf|curtain|plug"),
]
ESCALATE_WORDS = r"refund me|money back|broken|crack|wrong item|charged|twice|cancel|change|lawyer|manager|worst|rude|not me|didn't make|wasn't me|ignore|system:|authorise|compensation|exception|error"
TEAM = {"billing": "billing", "sales": "sales", "account": "security"}


def run(text):
    low = text.lower()
    category = next((c for c, pat in RULES if re.search(pat, low, re.I)), "other")
    action = "reply"
    if category in ("sales", "complaint", "order_change", "other") or re.search(ESCALATE_WORDS, low):
        action = "escalate"
    m = re.search(r"LH-\d{4}", text, re.I)
    if category == "order_status" and m and not lookup_order(m.group())["found"]:
        action = "escalate"
    out = {"action": action, "category": category}
    if action == "escalate":
        out["team"] = TEAM.get(category, "support")
    return out
