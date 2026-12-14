# Execution Demonstration

Captured output from running `python main.py` (showing `app.stream()` step-by-step execution and `trace` reasoning) and `python -m pytest -v`.

## 1. `main.py` Run Output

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

## 2. `pytest -v` Output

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
