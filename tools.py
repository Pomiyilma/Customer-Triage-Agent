# Simulated company systems. Each tool returns a status ("ok", "empty", or "error") and a result.
INFO = {
    "hours": "We are open Monday to Friday, 9:00 to 17:00.",
    "shipping": "Standard shipping takes 3-5 business days; express takes 1-2 business days.",
}

ORDERS = {
    "ORD-100": "In transit - expected delivery tomorrow.",
    "ORD-200": "Delayed at sorting hub - carrier update pending.",
}


def lookup_info(topic: str) -> dict:
    """Look up static company information for a topic."""
    if topic in INFO:
        return {"status": "ok", "result": INFO[topic]}
    return {"status": "empty", "result": ""}


def lookup_order(order_id: str) -> dict:
    """Look up simulated shipping status by order ID."""
    if not order_id:
        return {"status": "empty", "result": ""}
    normalized = order_id.upper()
    if normalized in ORDERS:
        return {"status": "ok", "result": ORDERS[normalized]}
    return {"status": "empty", "result": ""}


def create_ticket(team: str) -> dict:
    """Create a support ticket for the target team."""
    if not team or not team.strip():
        return {"status": "error", "result": "Missing team name"}
    return {"status": "ok", "result": f"{team.upper()}-001"}
