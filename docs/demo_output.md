# Visual Flow & Execution Demonstration

Open this file in **Markdown Preview** (VS Code: `Ctrl+Shift+V`, or on GitHub) to see the entire LangGraph Triage Agent visualized end-to-end alongside the real captured runs of `main.py` and `pytest -v`.

---

## 1. Full-Circle System Visualization (Nodes, Edges, Rules & Tools)

Every customer message enters at `START`, updates the shared `TriageState` clipboard as it moves through solid (fixed) and dashed (conditional) edges, and exits at `END`.

```mermaid
flowchart TD
    USER(["Customer Message + Empty Trace"]) --> START_NODE([START])
    START_NODE --> INPUT["input node (nodes/input.py): Clean whitespace & validate"]

    INPUT -.->|"status == 'error' (empty/invalid)"| OUTPUT
    INPUT -.->|"status == 'ok'"| TRIAGE["triage node (nodes/triage.py): Score rules, check negation & urgency"]

    RULES[("rules.py: RULES, PRIORITY, NEGATORS, URGENT_PHRASES")] -.->|"read by"| TRIAGE

    TRIAGE -.->|"urgent == True"| ESCALATE["escalate node (nodes/escalate.py): Urgent human handoff"]
    TRIAGE -.->|"category == 'billing'"| BILLING["billing node (nodes/billing.py): Refund / duplicate / account"]
    TRIAGE -.->|"category == 'technical'"| TECHNICAL["technical node (nodes/technical.py): Login help / tech ticket"]
    TRIAGE -.->|"category == 'shipping'"| SHIPPING["shipping node (nodes/shipping.py): Order lookup / delivery"]
    TRIAGE -.->|"category == 'general'"| GENERAL["general node (nodes/general.py): Info lookup / clarify"]
    TRIAGE -.->|"category == 'complaint'"| COMPLAINT["complaint node (nodes/complaint.py): Escalate complaint"]

    ESCALATE --> HELPERS
    BILLING --> HELPERS
    TECHNICAL --> HELPERS
    COMPLAINT --> HELPERS
    SHIPPING --> HELPERS
    SHIPPING --> TOOLS
    GENERAL --> TOOLS

    HELPERS["helpers.py: open_ticket_or_fallback()"] --> TOOLS[("tools.py: create_ticket, lookup_order, lookup_info")]
    TOOLS -.->|"status == 'ok' or 'degraded' fallback"| OUTPUT

    ESCALATE --> OUTPUT
    BILLING --> OUTPUT
    TECHNICAL --> OUTPUT
    SHIPPING --> OUTPUT
    GENERAL --> OUTPUT
    COMPLAINT --> OUTPUT

    OUTPUT["output node (nodes/output.py): Stamp trace finished"] --> END_NODE([END])
    END_NODE --> RESULT(["Final TriageState + app.stream() Path"])

    classDef entry fill:#0f172a,color:#f8fafc,stroke:#334155,stroke-width:2px;
    classDef core fill:#1e3a8a,color:#f8fafc,stroke:#60a5fa,stroke-width:2px;
    classDef desk fill:#065f46,color:#ecfdf5,stroke:#34d399,stroke-width:2px;
    classDef urgent fill:#991b1b,color:#fef2f2,stroke:#f87171,stroke-width:2px;
    classDef support fill:#78350f,color:#fffbeb,stroke:#fbbf24,stroke-width:2px;

    class START_NODE,END_NODE entry;
    class INPUT,TRIAGE,OUTPUT core;
    class BILLING,TECHNICAL,SHIPPING,GENERAL,COMPLAINT desk;
    class ESCALATE urgent;
    class RULES,HELPERS,TOOLS support;
```

**Legend:**
- **Solid arrows (`--->`)**: Fixed edges (`add_edge`) — always transition to the next node.
- **Dashed arrows (`-.->`)**: Conditional edges (`add_conditional_edges`) or data/tool calls — chosen dynamically at runtime from `TriageState`.

---

## 2. Full-Circle Execution Sequence (How One Run Moves Step-by-Step)

This sequence shows how `main.py` watches each step live via `app.stream()`, while `TriageState` accumulates updates and `trace` appends lines via `operator.add`:

```mermaid
sequenceDiagram
    actor Customer
    participant Runner as main.py (app.stream)
    participant Input as input_node
    participant Triage as triage_node
    participant Desk as billing_node / escalate_node
    participant Tools as helpers + tools.py
    participant Output as output_node

    Customer->>Runner: "Urgent: my payment failed"
    Runner->>Input: {message, trace: []}
    Input-->>Runner: [stream] status="ok", cleaned message
    Runner->>Triage: updated TriageState
    Triage-->>Runner: [stream] category="billing", urgent=True, scores, trace+
    Note over Runner,Desk: route() sees urgent=True -> picks "escalate"
    Runner->>Desk: updated TriageState
    Desk->>Tools: create_ticket("urgent-billing")
    Tools-->>Desk: {status: "ok", result: "URGENT-BILLING-001"}
    Desk-->>Runner: [stream] action="escalate_to_human", response, trace+
    Runner->>Output: updated TriageState
    Output-->>Runner: [stream] trace+ "output: finished"
    Runner-->>Customer: Path + Category + Action + Reply + Why (trace)
```

---

## 3. The Four Distinct Path Shapes in Action

```mermaid
flowchart LR
    subgraph P1["1. Standard Desk Path (Normal & Negated Urgency)"]
        direction LR
        A1([START]) --> A2[input] --> A3[triage] --> A4["billing / technical / shipping / general / complaint"] --> A5[output] --> A6([END])
    end

    subgraph P2["2. Urgent Escalation Path (Preserves Category)"]
        direction LR
        B1([START]) --> B2[input] --> B3[triage] --> B4[escalate] --> B5[output] --> B6([END])
    end

    subgraph P3["3. Invalid / Empty Input Failure (Short-Circuit)"]
        direction LR
        C1([START]) --> C2[input] -.->|"status == 'error'"| C3[output] --> C4([END])
    end

    subgraph P4["4. Tool Failure Recovery (Graceful Degradation)"]
        direction LR
        D1([START]) --> D2[input] --> D3[triage] --> D4["desk (status='degraded', fallback_manual_queue)"] --> D5[output] --> D6([END])
    end
```

---

## 4. Captured `main.py` Run Output (All 10 Scenarios)

```text
Customer: I was charged twice this month
  [stream] input -> ok
  [stream] triage -> billing
  [stream] billing -> check_duplicate_charge
  [stream] output -> ok
Path:     input -> triage -> billing -> output
Category: billing (urgent=False, status=ok)
Action:   check_duplicate_charge
Reply:    We will check for a duplicate charge. Reference: BILLING-001.
Why:
  - input: cleaned the message
  - triage: 'charged' gives billing +3
  - triage: 'twice' gives billing +1
  - triage: chose billing
  - billing: check_duplicate_charge
  - output: finished

Customer: The app crashes when I open it
  [stream] input -> ok
  [stream] triage -> technical
  [stream] technical -> open_tech_ticket
  [stream] output -> ok
Path:     input -> triage -> technical -> output
Category: technical (urgent=False, status=ok)
Action:   open_tech_ticket
Reply:    Sorry about that. Which device are you using? Reference: TECH-001.
Why:
  - input: cleaned the message
  - triage: 'crashes' gives technical +3
  - triage: chose technical
  - technical: open_tech_ticket
  - output: finished

Customer: What are your opening hours?
  [stream] input -> ok
  [stream] triage -> general
  [stream] general -> share_information
  [stream] output -> ok
Path:     input -> triage -> general -> output
Category: general (urgent=False, status=ok)
Action:   share_information
Reply:    We are open Monday to Friday, 9:00 to 17:00.
Why:
  - input: cleaned the message
  - triage: 'opening hours' gives general +3
  - triage: chose general
  - general: share_information
  - output: finished

Customer: This is unacceptable, worst service ever
  [stream] input -> ok
  [stream] triage -> complaint
  [stream] complaint -> escalate_to_human
  [stream] output -> ok
Path:     input -> triage -> complaint -> output
Category: complaint (urgent=False, status=ok)
Action:   escalate_to_human
Reply:    I am sorry. A person will follow up. Reference: COMPLAINT-001.
Why:
  - input: cleaned the message
  - triage: 'unacceptable' gives complaint +4
  - triage: 'worst' gives complaint +4
  - triage: chose complaint
  - complaint: escalate_to_human
  - output: finished

Customer: My refund failed with an error
  [stream] input -> ok
  [stream] triage -> billing
  [stream] billing -> review_refund
  [stream] output -> ok
Path:     input -> triage -> billing -> output
Category: billing (urgent=False, status=ok)
Action:   review_refund
Reply:    We will review your refund. Reference: BILLING-001.
Why:
  - input: cleaned the message
  - triage: 'refund' gives billing +3
  - triage: 'error' gives technical +2
  - triage: chose billing
  - billing: review_refund
  - output: finished

Customer: I can’t log in to pay my invoice
  [stream] input -> ok
  [stream] triage -> technical
  [stream] technical -> help_with_login
  [stream] output -> ok
Path:     input -> triage -> technical -> output
Category: technical (urgent=False, status=ok)
Action:   help_with_login
Reply:    Please try resetting your password. Did that work?
Why:
  - input: cleaned the message
  - triage: 'cannot log in' gives technical +4
  - triage: 'invoice' gives billing +2
  - triage: 'pay' gives billing +1
  - triage: chose technical
  - technical: help_with_login
  - output: finished

Customer: Where is my package? Tracking ORD-100 shows it was shipped
  [stream] input -> ok
  [stream] triage -> shipping
  [stream] shipping -> share_tracking_status
  [stream] output -> ok
Path:     input -> triage -> shipping -> output
Category: shipping (urgent=False, status=ok)
Action:   share_tracking_status
Reply:    Order ORD-100 status: In transit - expected delivery tomorrow.
Why:
  - input: cleaned the message
  - triage: 'tracking' gives shipping +3
  - triage: 'package' gives shipping +3
  - triage: 'shipped' gives shipping +3
  - triage: 'where' gives general +1
  - triage: chose shipping
  - shipping: share_tracking_status (ORD-100)
  - output: finished

Customer: Urgent: my payment failed and I need access now
  [stream] input -> ok
  [stream] triage -> billing
  [stream] escalate -> escalate_to_human
  [stream] output -> ok
Path:     input -> triage -> escalate -> output
Category: billing (urgent=True, status=ok)
Action:   escalate_to_human
Reply:    This has been marked urgent and escalated to a billing specialist. Reference: URGENT-BILLING-001.
Why:
  - input: cleaned the message
  - triage: 'payment' gives billing +2
  - triage: chose billing
  - triage: detected urgency ('urgent')
  - triage: escalating urgent billing inquiry
  - escalate: escalate_to_human
  - output: finished

Customer: This is not urgent, what are your opening hours?
  [stream] input -> ok
  [stream] triage -> general
  [stream] general -> share_information
  [stream] output -> ok
Path:     input -> triage -> general -> output
Category: general (urgent=False, status=ok)
Action:   share_information
Reply:    We are open Monday to Friday, 9:00 to 17:00.
Why:
  - input: cleaned the message
  - triage: 'opening hours' gives general +3
  - triage: chose general
  - triage: ignored 'urgent' (negated)
  - general: share_information
  - output: finished

Customer: I could not log in to view my account
  [stream] input -> ok
  [stream] triage -> technical
  [stream] technical -> help_with_login
  [stream] output -> ok
Path:     input -> triage -> technical -> output
Category: technical (urgent=False, status=ok)
Action:   help_with_login
Reply:    Please try resetting your password. Did that work?
Why:
  - input: cleaned the message
  - triage: 'could not log in' gives technical +4
  - triage: chose technical
  - technical: help_with_login
  - output: finished
```

---

## 5. Captured `pytest -v` Output (19/19 Passed)

```text
============================= test session starts =============================
platform win32 -- Python 3.11.9, pytest-9.2.0, pluggy-1.7.0 -- C:\Dev\iCog-LangGraph-Triage\.venv\Scripts\python.exe
cachedir: .pytest_cache
rootdir: C:\Dev\iCog-LangGraph-Triage
plugins: anyio-4.16.0, langsmith-0.16.12
collecting ... collected 19 items

test/test_triage.py::test_route[I was charged twice this month-billing] PASSED [  5%]
test/test_triage.py::test_route[The app crashes when I open it-technical] PASSED [ 10%]
test/test_triage.py::test_route[What are your opening hours?-general] PASSED [ 15%]
test/test_triage.py::test_route[This is unacceptable, worst service ever-complaint] PASSED [ 21%]
test/test_triage.py::test_route[My refund failed with an error-billing] PASSED [ 26%]
test/test_triage.py::test_route[I can’t log in to pay my invoice-technical] PASSED [ 31%]
test/test_triage.py::test_route[It is not broken, I just want a refund-billing] PASSED [ 36%]
test/test_triage.py::test_route[banana-general] PASSED                   [ 42%]
test/test_triage.py::test_route[Where is my package? Tracking ORD-100 shows shipped-shipping] PASSED [ 47%]
test/test_triage.py::test_route[My delivery is delayed and never arrived-shipping] PASSED [ 52%]
test/test_triage.py::test_route[I could not log in-technical] PASSED     [ 57%]
test/test_triage.py::test_route[I received no refund-billing] PASSED     [ 63%]
test/test_triage.py::test_route[The app crashed while checking opening hours-technical] PASSED [ 68%]
test/test_triage.py::test_normal_shipping_lookup_stream_path PASSED      [ 73%]
test/test_triage.py::test_urgent_escalates_and_preserves_category PASSED [ 78%]
test/test_triage.py::test_negated_urgency_does_not_escalate PASSED       [ 84%]
test/test_triage.py::test_failure_empty_input_short_circuits PASSED      [ 89%]
test/test_triage.py::test_failure_tool_error_recovers_gracefully PASSED  [ 94%]
test/test_triage.py::test_unclear_and_contradictory_inputs PASSED        [100%]

============================= 19 passed in 1.90s ==============================
```
