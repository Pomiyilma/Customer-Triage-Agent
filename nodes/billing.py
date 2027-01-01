import re

import tools
from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def billing_node(state: TriageState) -> dict: #handle billing inquiries and open a billing support ticket
    raw = state["message"]
    text = raw.lower()
    extra_traces: list[str] = []
    details: list[str] = []

    if "refund" in text:
        action = "review_refund"
        prefix = "We will review your refund."
    elif "twice" in text:
        action = "check_duplicate_charge"
        prefix = "We will check for a duplicate charge."
    else:
        action = "review_account"
        prefix = "We will review your billing."

    inv_match = re.search(r"\bINV-\d+\b", raw, re.IGNORECASE)  #INV-100
    if inv_match:
        invoice_id = inv_match.group(0).upper()
        inv = tools.lookup_invoice(invoice_id)
        if inv.get("status") == "ok":
            extra_traces.append(
                f"billing: lookup_invoice ({invoice_id} -> {inv['invoice_state']})"
            )
            details.append(inv["result"])
        else:
            extra_traces.append(f"billing: lookup_invoice ({invoice_id} -> empty)")

    kb = tools.search_kb(raw)
    if kb.get("status") == "ok":
        kb_id = kb["hits"][0]["id"]
        extra_traces.append(f"billing: search_kb -> {kb_id}")
        details.append(kb["result"])

    full_prefix = f"{prefix} {' '.join(details)}".strip()
    result = open_ticket_or_fallback("billing", action, full_prefix)
    result["trace"] = extra_traces + result["trace"]
    return result
