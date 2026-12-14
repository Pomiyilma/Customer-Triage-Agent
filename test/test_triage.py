import pytest

import tools
from graph import build_graph
from main import run_with_stream

CASES = [
    ("I was charged twice this month", "billing"),
    ("The app crashes when I open it", "technical"),
    ("What are your opening hours?", "general"),
    ("This is unacceptable, worst service ever", "complaint"),
    ("My refund failed with an error", "billing"),
    ("I can’t log in to pay my invoice", "technical"),
    ("It is not broken, I just want a refund", "billing"),
    ("banana", "general"),
    # Milestone 4: 5th category (shipping) & misclassification fixes
    ("Where is my package? Tracking ORD-100 shows shipped", "shipping"),
    ("My delivery is delayed and never arrived", "shipping"),
    ("I could not log in", "technical"),
    ("I received no refund", "billing"),
    ("The app crashed while checking opening hours", "technical"),
]


@pytest.mark.parametrize("message, expected", CASES)
def test_route(message, expected):
    result = build_graph().invoke({"message": message, "trace": []})
    assert result["category"] == expected


def test_normal_shipping_lookup_stream_path():
    app = build_graph()
    result, path = run_with_stream(app, "Can you track package ORD-100?", print_steps=False)
    assert path == ["input", "triage", "shipping", "output"]
    assert result["category"] == "shipping"
    assert result["action"] == "share_tracking_status"
    assert result["status"] == "ok"
    assert "ORD-100" in result["response"]


def test_urgent_escalates_and_preserves_category():
    app = build_graph()
    result, path = run_with_stream(
        app, "Urgent: I was charged twice on my card", print_steps=False
    )
    assert path == ["input", "triage", "escalate", "output"]
    assert result["urgent"] is True
    assert result["category"] == "billing"
    assert result["action"] == "escalate_to_human"
    assert "URGENT-BILLING-001" in result["response"]


def test_negated_urgency_does_not_escalate():
    app = build_graph()
    result, path = run_with_stream(
        app, "This is not urgent, what are your opening hours?", print_steps=False
    )
    assert path == ["input", "triage", "general", "output"]
    assert result["urgent"] is False
    assert result["category"] == "general"
    assert result["action"] == "share_information"


def test_failure_empty_input_short_circuits():
    app = build_graph()
    result, path = run_with_stream(app, "   ", print_steps=False)
    assert path == ["input", "output"]
    assert result["status"] == "error"
    assert result["category"] == "invalid"
    assert result["action"] == "request_valid_input"


def test_failure_tool_error_recovers_gracefully(monkeypatch):
    def broken_ticket(_team: str) -> dict:
        return {"status": "error", "result": "Ticketing database offline"}

    monkeypatch.setattr(tools, "create_ticket", broken_ticket)
    app = build_graph()
    result, path = run_with_stream(app, "I was charged twice this month", print_steps=False)
    assert path == ["input", "triage", "billing", "output"]
    assert result["status"] == "degraded"
    assert result["action"] == "fallback_manual_queue"
    assert any("create_ticket failed" in entry for entry in result["trace"])


def test_unclear_and_contradictory_inputs():
    app = build_graph()

    unclear = app.invoke({"message": "banana", "trace": []})
    assert unclear["category"] == "general"
    assert unclear["action"] == "ask_for_details"

    contradictory = app.invoke(
        {"message": "It is not broken, I just want a refund", "trace": []}
    )
    assert contradictory["category"] == "billing"
    assert contradictory["action"] == "review_refund"
    assert any("ignored 'broken' (negated)" in line for line in contradictory["trace"])
