import re

import tools
from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def shipping_node(state: TriageState) -> dict:
    """Handle shipping inquiries via order lookup, policy info, or a shipping ticket."""
    text = state["message"]
    order_match = re.search(r"\bORD-\d+\b", text, re.IGNORECASE)

    if order_match:
        order_id = order_match.group(0).upper()
        order_info = tools.lookup_order(order_id)
        if order_info.get("status") == "ok":
            return {
                "status": "ok",
                "action": "share_tracking_status",
                "response": f"Order {order_id} status: {order_info['result']}",
                "trace": [f"shipping: share_tracking_status ({order_id})"],
            }
        return open_ticket_or_fallback(
            team="shipping",
            success_action="investigate_missing_order",
            reply_prefix=f"We could not find tracking for {order_id} and opened an investigation.",
        )

    lowered = text.lower()
    if any(word in lowered for word in ("delayed", "never", "not delivered", "lost", "damaged")):
        return open_ticket_or_fallback(
            team="shipping",
            success_action="investigate_delivery_issue",
            reply_prefix="We are checking your delivery issue with the carrier.",
        )

    info = tools.lookup_info("shipping")
    if info.get("status") == "ok":
        return {
            "status": "ok",
            "action": "share_shipping_info",
            "response": info["result"],
            "trace": ["shipping: share_shipping_info"],
        }

    return {
        "status": "degraded",
        "action": "ask_for_order_id",
        "response": "Could you share your order number (e.g., ORD-100) so we can check?",
        "trace": ["shipping: ask_for_order_id"],
    }
