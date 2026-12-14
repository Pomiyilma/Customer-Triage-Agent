from langgraph.graph import END, START, StateGraph

from nodes.billing import billing_node
from nodes.complaint import complaint_node
from nodes.escalate import escalate_node
from nodes.general import general_node
from nodes.input import input_node
from nodes.output import output_node
from nodes.shipping import shipping_node
from nodes.technical import technical_node
from nodes.triage import triage_node
from state import TriageState

DESKS = {
    "billing": billing_node,
    "technical": technical_node,
    "shipping": shipping_node,
    "general": general_node,
    "complaint": complaint_node,
}


def after_input(state: TriageState) -> str:
    """Short-circuit invalid or empty inputs straight to output."""
    if state.get("status") == "error":
        return "output"
    return "triage"


def route(state: TriageState) -> str:
    """Route urgent inquiries to escalation; otherwise route by category."""
    if state.get("urgent"):
        return "escalate"
    return state["category"]


def build_graph():
    """Build and compile the customer service triage StateGraph."""
    graph = StateGraph(TriageState)

    graph.add_node("input", input_node)
    graph.add_node("triage", triage_node)
    graph.add_node("escalate", escalate_node)
    graph.add_node("output", output_node)

    for name, node in DESKS.items():
        graph.add_node(name, node)
        graph.add_edge(name, "output")

    graph.add_edge(START, "input")
    graph.add_conditional_edges("input", after_input, ["triage", "output"])
    graph.add_conditional_edges("triage", route, [*DESKS, "escalate"])
    graph.add_edge("escalate", "output")
    graph.add_edge("output", END)

    return graph.compile()
