from state import TriageState


def input_node(state: TriageState) -> dict:
    """Validate and normalize whitespace on the incoming customer message."""
    raw = state.get("message")
    message = " ".join(raw.split()) if isinstance(raw, str) else ""

    if not message:
        return {
            "message": "",
            "category": "invalid",
            "urgent": False,
            "scores": {},
            "status": "error",
            "action": "request_valid_input",
            "response": "No message was provided. Please enter your inquiry.",
            "trace": ["input: empty or invalid message error"],
        }

    return {
        "message": message,
        "category": "",
        "urgent": False,
        "scores": {},
        "status": "ok",
        "action": "",
        "response": "",
        "trace": ["input: cleaned the message"],
    }
