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


def test_priority1_billing_invoice_and_kb_orchestration():
    app = build_graph()
    result, path = run_with_stream(
        app, "I was charged twice on invoice INV-100", print_steps=False
    )
    assert path == ["input", "triage", "billing", "output"]
    assert result["category"] == "billing"
    assert result["action"] == "check_duplicate_charge"
    assert "$49.00" in result["response"]
    assert any("lookup_invoice (INV-100 -> duplicate_charge)" in t for t in result["trace"])
    assert any("search_kb -> KB-02" in t for t in result["trace"])


def test_priority1_shipping_delayed_order_chains_carrier_alert():
    app = build_graph()
    result, path = run_with_stream(app, "Check my delayed package ORD-200", print_steps=False)
    assert path == ["input", "triage", "shipping", "output"]
    assert result["action"] == "investigate_delivery_issue"
    assert "Carrier alert:" in result["response"]
    assert any("lookup_order (ORD-200 -> delayed)" in t for t in result["trace"])
    assert any("check_carrier_alerts -> active alert" in t for t in result["trace"])


def test_priority1_general_uses_kb_search_for_location():
    app = build_graph()
    result = app.invoke({"message": "Where is your office location?", "trace": []})
    assert result["category"] == "general"
    assert result["action"] == "share_information"
    assert tools.KB_ARTICLES[-1]["answer"] in result["response"]
    assert any("search_kb -> KB-05" in t for t in result["trace"])


def test_priority1_tools_customer_and_sequential_tickets():
    cust = tools.lookup_customer("CUST-1")
    assert cust["status"] == "ok"
    assert cust["result"]["tier"] == "vip"

    t1 = tools.create_ticket("audit")
    t2 = tools.create_ticket("audit")
    assert t1["result"] == "AUDIT-001"
    assert t2["result"] == "AUDIT-002"


def test_priority2_tfidf_handles_unseen_phrasing():
    app = build_graph()

    billing_res = app.invoke(
        {"message": "I got double debited on my bank statement", "trace": []}
    )
    assert billing_res["category"] == "billing"
    assert billing_res["confidence"] > 0.2
    assert any("semantic 'billing'" in t for t in billing_res["trace"])

    tech_res = app.invoke(
        {"message": "I am unable to sign in to my dashboard", "trace": []}
    )
    assert tech_res["category"] == "technical"
    assert any("semantic 'technical'" in t for t in tech_res["trace"])


def test_priority2_separates_emotion_from_topic():
    app = build_graph()
    result = app.invoke(
        {"message": "I am furious that my package ORD-200 is delayed", "trace": []}
    )
    assert result["category"] == "shipping"
    assert result["emotion"] == "furious"
    assert result["action"] == "investigate_delivery_issue"
    assert result["beliefs"]["emotion"]["label"] == "furious"
    assert result["beliefs"]["urgency"]["strength"] >= 0.55

    calm_res = app.invoke(
        {"message": "I am not angry, just checking my bill", "trace": []}
    )
    assert calm_res["category"] == "billing"
    assert calm_res["emotion"] == "calm"


def test_priority2_belief_revision_and_customer_prior():
    app = build_graph()

    vip_res = app.invoke(
        {
            "message": "My refund failed with an error",
            "customer_id": "CUST-1",
            "trace": [],
        }
    )
    assert vip_res["category"] == "billing"
    assert vip_res["beliefs"]["urgency"]["strength"] >= 0.30
    assert any("customer prior" in r for r in vip_res["beliefs"]["revisions"])

    neg_urg = app.invoke(
        {"message": "This is not urgent, what are your opening hours?", "trace": []}
    )
    assert neg_urg["beliefs"]["urgency"]["strength"] == 0.05
    assert any("revised urgency down" in r for r in neg_urg["beliefs"]["revisions"])

    gibberish = app.invoke({"message": "banana", "trace": []})
    assert gibberish["category"] == "general"
    assert gibberish["confidence"] <= 0.20


def test_web_app_stream_payload():
    from web_app import execute_triage_stream

    payload = execute_triage_stream("I was charged twice on INV-100")
    assert payload["path"] == ["input", "triage", "billing", "output"]
    assert [step["node"] for step in payload["steps"]] == payload["path"]
    assert payload["state"]["category"] == "billing"
    assert payload["state"]["action"] == "check_duplicate_charge"
    assert len(payload["tickets"]) >= 1

