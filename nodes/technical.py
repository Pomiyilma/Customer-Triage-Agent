import re

from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def technical_node(state: TriageState) -> dict:
    """Handle technical issues, guiding login resets or opening a tech ticket."""
    text = state["message"].lower()

    if re.search(r"log ?in|password", text):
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
