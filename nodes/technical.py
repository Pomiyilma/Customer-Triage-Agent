import re

import tools
from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def technical_node(state: TriageState) -> dict:
    """Handle technical issues using KB guidance for login or opening a tech ticket."""
    text = state["message"].lower()

    if re.search(r"log ?in|password", text):
        kb = tools.search_kb("login password reset")
        if kb.get("status") == "ok":
            kb_id = kb["hits"][0]["id"]
            return {
                "status": "ok",
                "action": "help_with_login",
                "response": kb["result"],
                "trace": [f"technical: search_kb -> {kb_id}", "technical: help_with_login"],
            }
        return {
            "status": "ok",
            "action": "help_with_login",
            "response": "Please try resetting your password. Did that work?",
            "trace": ["technical: help_with_login"],
        }

    return open_ticket_or_fallback(
        team="tech",
        success_action="open_tech_ticket",
        reply_prefix="Sorry about that. Which device are you using?",
        node_name="technical",
    )
