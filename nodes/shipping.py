import re

import tools
from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def shipping_node(state: TriageState) -> dict: #orchestrate order lookup, carrier alerts, kb info, and shipping tickets
    text = state["message"]
    order_match = re.search(r"\bORD-\d+\b", text, re.IGNORECASE)

    if order_match:
        order_id = order_match.group(0).upper()
        order_info = tools.lookup_order(order_id)
        if order_info.get("status") == "ok":
            order_state = order_info.get("order_state", "")
            if order_state in {"delayed", "lost"}:
                extra_traces = [f"shipping: lookup_order ({order_id} -> {order_state})"]
                alert = tools.check_carrier_alerts()
                alert_note = ""
                if alert.get("status") == "ok":
                    extra_traces.append("shipping: check_carrier_alerts -> active alert")
                    alert_note = f" Carrier alert: {alert['result']}"
                result = open_ticket_or_fallback(
                    team="shipping",
                    success_action="investigate_delivery_issue",
                    reply_prefix=f"Order {order_id}: {order_info['result']}{alert_note}",
                )
                result["trace"] = extra_traces + result["trace"]
                return result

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
        extra_traces: list[str] = []
        alert = tools.check_carrier_alerts()
        alert_note = ""
        if alert.get("status") == "ok":
            extra_traces.append("shipping: check_carrier_alerts -> active alert")
            alert_note = f" Note: {alert['result']}"
        result = open_ticket_or_fallback(
            team="shipping",
            success_action="investigate_delivery_issue",
            reply_prefix=f"We are checking your delivery issue with the carrier.{alert_note}",
        )
        result["trace"] = extra_traces + result["trace"]
        return result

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
