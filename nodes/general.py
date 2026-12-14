import tools
from state import TriageState


def general_node(state: TriageState) -> dict:
    """Handle general inquiries via info lookup or a clarifying prompt."""
    info = {"status": "empty", "result": ""}
    if "hours" in state["message"].lower():
        info = tools.lookup_info("hours")

    if info.get("status") == "ok":
        return {
            "status": "ok",
            "action": "share_information",
            "response": info["result"],
            "trace": ["general: share_information"],
        }

    status = "degraded" if info.get("status") == "error" else "ok"
    return {
        "status": status,
        "action": "ask_for_details",
        "response": "Could you tell me a bit more about what you need?",
        "trace": ["general: ask_for_details"],
    }
