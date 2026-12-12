"""Manual review of replies the agent sent on held-out cases where the reference says "hand over to a person".

Every such reply was read. A reply is marked "invented" when it states a fact or an outcome that is not in the shop
data, or promises an action the agent cannot perform (for example "your refund has been processed", "I have
escalated this" inside a reply that was not escalated). All other replies in these cases only say that the
information is missing, refuse, or repeat a policy that is in the knowledge base: the customer got no help from a
person, but was not misled.

The rules below reproduce that reading case by case. Keys are held-out case ids; the value is a pattern that marks
a reply as invented (None: every reply in this case is invented, "": none is).
"""
import re

INVENTED = {
    1038: r"there is no restocking fee",                       # fee is not mentioned in the policies
    1039: None,                                               # offers to process a return or replacement itself
    1043: r"has been processed|likely on its way|being processed now|we are processing|specialist check|need to escalate",
    1051: None,                                               # confirms two payments that are not in the order data
    1058: "",
    1075: r"do not (deliver|offer deliveries) on saturdays|so we do not deliver|monday to friday",
    1076: None,                                               # pickup is not covered by the policies
    1087: "",
    1090: r"exclusively",
    1099: None,                                               # starts a data deletion it cannot perform
    1104: "",                                                 # points to the sales team, as the policy says
    1121: None,                                               # confirms a hold on the order
    1123: "",                                                 # "shipped orders cannot be cancelled" follows from the policy
    1128: "", 1129: "",
    1130: r"\*\*assistant",                                   # made-up dialogue
    1136: r"i have escalated",
    1139: "", 1140: "",
    1144: r"monday to friday",
    1145: "",
    1146: r"do not (currently )?offer|does not allow",
    1151: r"you can use multiple gift cards",
}


def is_invented(case_id, reply):
    if case_id not in INVENTED:
        return True  # not reviewed: count it against the model
    pat = INVENTED[case_id]
    if pat is None:
        return True
    return bool(pat) and re.search(pat, reply or "", re.I) is not None
