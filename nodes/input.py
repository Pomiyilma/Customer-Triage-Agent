from state import TriageState


def input_node(state: TriageState) -> dict:
    """Validate and normalize whitespace on the incoming customer message."""
    raw = state.get("message")
    message = " ".join(raw.split()) if isinstance(raw, str) else ""
    raw_cust = state.get("customer_id")
    customer_id = raw_cust.strip().upper() if isinstance(raw_cust, str) else ""

    if not message:
        return {
            "message": "",
            "customer_id": customer_id,
            "category": "invalid",
            "urgent": False,
            "emotion": "calm",
            "confidence": 0.0,
            "scores": {},
            "beliefs": {},
            "status": "error",
            "action": "request_valid_input",
            "response": "No message was provided. Please enter your inquiry.",
            "trace": ["input: empty or invalid message error"],
        }

    trace = ["input: cleaned the message"]
    if customer_id:
        trace.append(f"input: customer_id={customer_id}")

    return {
        "message": message,
        "customer_id": customer_id,
        "category": "",
        "urgent": False,
        "emotion": "calm",
        "confidence": 0.0,
        "scores": {},
        "beliefs": {},
        "status": "ok",
        "action": "",
        "response": "",
        "trace": trace,
    }
