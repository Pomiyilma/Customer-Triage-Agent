from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def billing_node(state: TriageState) -> dict:
    """Handle billing inquiries and open a billing support ticket."""
    text = state["message"].lower()

    if "refund" in text:
        action = "review_refund"
        prefix = "We will review your refund."
    elif "twice" in text:
        action = "check_duplicate_charge"
        prefix = "We will check for a duplicate charge."
    else:
        action = "review_account"
        prefix = "We will review your billing."

    return open_ticket_or_fallback("billing", action, prefix)
