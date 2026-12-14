from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def escalate_node(state: TriageState) -> dict:
    """Route urgent inquiries directly to human escalation while preserving category."""
    category = state.get("category") or "general"
    return open_ticket_or_fallback(
        team=f"urgent-{category}",
        success_action="escalate_to_human",
        reply_prefix=f"This has been marked urgent and escalated to a {category} specialist.",
        node_name="escalate",
    )
