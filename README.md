# Customer Service Triage Agent (LangGraph)

A deterministic, stateful customer service triage agent built with Python and **LangGraph** (`StateGraph`). It validates incoming customer messages, scores evidence across five departments (`billing`, `technical`, `shipping`, `general`, `complaint`), checks for negated descriptors and urgency, routes dynamically via conditional edges, executes simulated deterministic tools, and records a full execution trace.

No paid APIs, LLMs, or GPUs are required.

---

## Project Structure

```text
iCog-LangGraph-Triage/
├── docs/
│   ├── architecture.md      # Mermaid & ASCII graph diagrams, state contract, paths
│   └── demo_output.md       # Captured main.py stream runs and pytest output
├── nodes/
│   ├── billing.py           # Billing desk (refund, duplicate charge, account review)
│   ├── complaint.py         # Complaint desk (human escalation)
│   ├── escalate.py          # Urgent human handoff (preserves detected category)
│   ├── general.py           # General desk (company info lookup or clarification)
│   ├── helpers.py           # Shared ticket creation + graceful tool-failure fallback
│   ├── input.py             # Input validation & whitespace normalization
│   ├── output.py            # Terminal trace marker
│   ├── shipping.py          # Shipping desk (order lookup, delivery issues, policy)
│   ├── technical.py         # Technical desk (login guidance or tech ticket)
│   └── triage.py            # Rule scoring, span deduplication, negation & urgency
├── test/
│   └── test_triage.py       # Pytest suite (routing, stream paths, failures, edge cases)
├── graph.py                 # StateGraph wiring and conditional routers
├── main.py                  # Stream-based CLI runner (app.stream)
├── rules.py                 # Weighted keyword rules, priority ties, negators, urgency
├── state.py                 # TriageState TypedDict schema
├── tools.py                 # Deterministic simulated tools (info, orders, tickets)
└── requirements.txt         # Python dependencies
```

---

## Setup

### Linux / macOS / WSL
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

### Windows (PowerShell)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

---

## How to Run

Run the predefined demonstration inquiries (using `app.stream()` to print each step live) followed by interactive mode:
```bash
python main.py
```

Run the automated test suite:
```bash
pytest -v
```

---

## Architecture

See [docs/architecture.md](docs/architecture.md) for the full Mermaid flowchart, ASCII diagram, and state specification.

At runtime, each inquiry flows through a LangGraph `StateGraph`:
1. **`input`**: Validates and normalizes the message. Empty or whitespace-only inputs set `status="error"` and short-circuit directly to `output` (`START -> input -> output -> END`).
2. **`triage`**: Normalizes text (including contractions like `can't` -> `cannot` and `n't` -> `not`), scores phrases longest-first without overlapping double-counts, applies negation checks, selects the highest-scoring department (with `PRIORITY` tie-breaking), and checks for non-negated urgency.
3. **Conditional routing (`route`)**:
   - If `urgent == True`, routes to **`escalate`** (`input -> triage -> escalate -> output`).
   - Otherwise routes to the chosen desk: **`billing`**, **`technical`**, **`shipping`**, **`general`**, or **`complaint`**.
4. **Desk / Escalate nodes**: Call deterministic tools in `tools.py` (`lookup_info`, `lookup_order`, `create_ticket`). Every tool returns a structured `{"status": ..., "result": ...}` dict; failures degrade gracefully to `action="fallback_manual_queue"`.
5. **`output`**: Finalizes the accumulated `trace` and exits.

---

## Design Decisions

1. **Weighted scoring + `PRIORITY` tie-breaker instead of first-match `if/elif`**:
   - Mixed inquiries like `"My refund failed with an error"` contain keywords for multiple teams (`refund` +3 for `billing`, `error` +2 for `technical`). Weighted scoring picks `billing` deterministically and logs every rule contribution in `trace`.
   - When two departments tie, `PRIORITY = ["complaint", "billing", "shipping", "technical", "general"]` resolves the tie predictably.
2. **Longest-phrase-first span matching (`_overlaps`)**:
   - Prevents a multi-word phrase like `"opening hours"` (+3) from also firing `"hours"` (+2) on the same substring. Without this, `"The app crashed while checking opening hours"` gave `general` 5 points and overrode `"crashed"` (+3).
3. **Contextual negation & `"this is not urgent"`**:
   - Negators (`not`, `no`, `never`, `non`) within the two preceding words suppress descriptors like `"not broken"` or `"not urgent"`, so `"This is not urgent, what are your opening hours?"` does **not** trigger escalation.
   - Multi-word failure phrases like `"could not log in"` and `"no refund"` are matched longest-first before single words (`"log in"`, `"refund"`), preventing naive negation from discarding genuine problems (`"I could not log in"` -> `technical`, `"I received no refund"` -> `billing`).
4. **Dedicated `escalate` node preserving `category`**:
   - Instead of overwriting `category`, `triage` keeps the underlying department (`billing`, `shipping`, etc.) and sets `urgent=True`. The router branches to `escalate`, making urgency visible in `app.stream()` paths while tagging the ticket `URGENT-<CATEGORY>-001`.
5. **What counts as a failure & recovery**:
   - **Input failure**: Empty/whitespace input is caught in `input_node` (`status="error"`, `category="invalid"`) and short-circuits to `output` instead of masquerading as a `general` inquiry.
   - **Tool failure**: `tools.create_ticket` returning `status != "ok"` triggers `open_ticket_or_fallback()` in `nodes/helpers.py`, setting `status="degraded"`, `action="fallback_manual_queue"`, and recording the tool failure in `trace`.
6. **Why LangGraph instead of a plain sequential script**:
   - LangGraph separates state schema (`TriageState`), node work, and routing decisions (`add_conditional_edges`), accumulates per-node updates via reducers (`Annotated[list, operator.add]`), and gives step-by-step observability through `app.stream()`.

---

## Results & Verification

- **Execution demo**: Full `app.stream()` output across all 6 Slide 22 inquiries plus shipping, urgent escalation, negated urgency, and fixed misclassifications is saved in [docs/demo_output.md](docs/demo_output.md).
- **Test suite**: `pytest -v` passes **19/19** test cases covering:
  - Standard routing across all 5 categories (`billing`, `technical`, `shipping`, `general`, `complaint`)
  - `app.stream()` node path assertions
  - Urgent escalation vs. `"this is not urgent"`
  - Input validation failure (`"   "`) and simulated ticketing tool failure (`monkeypatch`)
  - Unclear (`"banana"`), contradictory (`"It is not broken, I just want a refund"`), and fixed misclassification cases (`"I could not log in"`, `"I received no refund"`, `"The app crashed while checking opening hours"`).

---

## Known Limitations

- **Vocabulary brittleness**: Purely rule-based matching will fall back to `general` on unseen synonyms, slang, or typos (e.g., `"my card was double billed"` works via `billed`, while `"my card got debited twice"` relies only on `twice`).
- **Two-word negation window**: Complex long-distance negation (e.g., `"I do not think this is really urgent"`) outside the 2-word lookback window is not caught.
- **Single-desk routing**: Each inquiry routes to one primary department rather than splitting multi-intent messages across two desks in parallel.
- **Simulated tools**: `tools.py` uses in-memory dictionaries (`INFO`, `ORDERS`) and static ticket IDs (`*-001`) rather than external databases or persistent checkpoints.
