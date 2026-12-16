from state import TriageState


def input_node(state: TriageState) -> dict:   #validates and normalizes whitespace on the incoming customer message
    raw = state.get("message")   #could've done state["message"] but keyerror if "" blank. This just returns None
    message = " ".join(raw.split()) if isinstance(raw, str) else ""

    if not message:   #falsy / invalid inputN --> outputN (no triage) so specifying states here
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

    return {        #defaults, bc every part of state needs to exist for the upcoming nodes
        "message": message,
        "category": "",
        "urgent": False,   
        "scores": {},
        "status": "ok",
        "action": "",
        "response": "",
        "trace": ["input: cleaned the message"]
    }
