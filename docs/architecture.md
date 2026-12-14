# Triage Agent Architecture

## Graph Topology (Mermaid)

```mermaid
flowchart TD
    START([START]) --> input[input<br/>validate & clean message]
    input -->|status == 'error'| output[output<br/>finalize trace]
    input -->|status == 'ok'| triage[triage<br/>score categories & urgency]

    triage -->|urgent == True| escalate[escalate<br/>urgent human handoff]
    triage -->|category == 'billing'| billing[billing<br/>refund / duplicate / account]
    triage -->|category == 'technical'| technical[technical<br/>login help / tech ticket]
    triage -->|category == 'shipping'| shipping[shipping<br/>order lookup / delivery ticket]
    triage -->|category == 'general'| general[general<br/>info lookup / clarify]
    triage -->|category == 'complaint'| complaint[complaint<br/>escalate to human]

    escalate --> output
    billing --> output
    technical --> output
    shipping --> output
    general --> output
    complaint --> output
    output --> END([END])
```

## ASCII Overview

```text
START
  |
  v
[input] --(status == "error")----------------------------+
  |                                                      |
  | (status == "ok")                                     |
  v                                                      |
[triage]                                                 |
  |-- urgent == True -----------> [escalate] ------------+
  |-- category == "billing" ----> [billing] -------------+
  |-- category == "technical" --> [technical] -----------+--> [output] --> END
  |-- category == "shipping" ---> [shipping] ------------+
  |-- category == "general" ----> [general] -------------+
  +-- category == "complaint" --> [complaint] -----------+
```

## Components & Shared State

### `TriageState` (`state.py`)
| Field | Type | Purpose |
| --- | --- | --- |
| `message` | `str` | Customer inquiry (whitespace-normalized by `input`) |
| `category` | `str` | Selected desk (`billing`, `technical`, `shipping`, `general`, `complaint`, or `invalid`) |
| `urgent` | `bool` | Whether non-negated urgency was detected |
| `scores` | `dict` | Per-category evidence scores computed by `triage` |
| `status` | `str` | Execution health (`ok`, `degraded`, or `error`) |
| `action` | `str` | Recommended action taken by the terminal/desk node |
| `response` | `str` | Customer-facing reply |
| `trace` | `Annotated[list, operator.add]` | Step-by-step reasoning and tool audit log accumulated across nodes |

### Execution Paths
1. **Standard inquiry**: `START -> input -> triage -> <desk> -> output -> END`
2. **Urgent inquiry** (e.g., `"Urgent: I was charged twice"`): `START -> input -> triage -> escalate -> output -> END`
3. **Negated urgency** (e.g., `"This is not urgent, what are your opening hours?"`): `START -> input -> triage -> general -> output -> END`
4. **Invalid / empty input** (e.g., `"   "`): `START -> input -> output -> END`
5. **Tool failure recovery** (`create_ticket` returns `status="error"`): `START -> input -> triage -> <desk> -> output -> END` with `status="degraded"` and `action="fallback_manual_queue"`
