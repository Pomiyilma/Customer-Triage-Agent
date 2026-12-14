import tools


def open_ticket_or_fallback(
    team: str,
    success_action: str,
    reply_prefix: str,
    node_name: str | None = None,
) -> dict:
    """Create a ticket and fall back gracefully if the ticketing tool fails."""
    label = node_name or team
    ticket_res = tools.create_ticket(team)
    if ticket_res.get("status") != "ok":
        return {
            "status": "degraded",
            "action": "fallback_manual_queue",
            "response": (
                "Our ticketing system is temporarily unavailable. "
                "Your request has been queued for manual follow-up."
            ),
            "trace": [
                f"{label}: create_ticket failed ({ticket_res.get('status')}), "
                "fell back to manual queue"
            ],
        }

    ticket = ticket_res["result"]
    return {
        "status": "ok",
        "action": success_action,
        "response": f"{reply_prefix} Reference: {ticket}.",
        "trace": [f"{label}: {success_action}"],
    }
