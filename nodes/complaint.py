from nodes.helpers import open_ticket_or_fallback
from state import TriageState


def complaint_node(state: TriageState) -> dict:
    """Escalate customer complaints to a human agent."""
    return open_ticket_or_fallback(
        team="complaint",
        success_action="escalate_to_human",
        reply_prefix="I am sorry. A person will follow up.",
    )
