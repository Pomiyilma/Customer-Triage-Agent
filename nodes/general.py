import tools
from state import TriageState


def general_node(state: TriageState) -> dict: #handle general inquiries via info lookup, KB search, or clarification
    raw = state["message"]
    if "hours" in raw.lower():
        info = tools.lookup_info("hours")
        if info.get("status") == "ok":
            return {
                "status": "ok",
                "action": "share_information",
                "response": info["result"],
                "trace": ["general: share_information"],
            }

    kb = tools.search_kb(raw)
    if kb.get("status") == "ok":
        kb_id = kb["hits"][0]["id"]
        return {
            "status": "ok",
            "action": "share_information",
            "response": kb["result"],
            "trace": [f"general: search_kb -> {kb_id}", "general: share_information"],
        }

    status = "degraded" if kb.get("status") == "error" else "ok"
    return {
        "status": status,
        "action": "ask_for_details",
        "response": "Could you tell me a bit more about what you need?",
        "trace": ["general: ask_for_details"],
    }
