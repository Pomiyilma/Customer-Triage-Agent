# Customer Service Triage Agent

**Author:** Pomi Yilma  
**Email:** pomiyilma@gmail.com  
**Date:** 16 December 2026

A single-agent customer service triage system built with Python and LangGraph. A customer writes a inquiry. The agent classifies it, chooses the next step from the current state, calls a local tool, and returns a category, a recommended action, and a reply without API call or LLM

---

## What problem is being solved:

A support desk receives mixed messages all day: a double charge, a crashing app, a late parcel, a question about opening hours, or an angry complaint. Someone has to decide which desk should handle it, what to do next, and what to tell the customer.

This project is that first decision, running as a stateful agent. It fits a small support team that wants every message to leave a visible path: which node ran, which rule or similarity score fired, which tool answered, and what the customer was told. The company systems behind it are simulated in `tools.py`, so the agent can be demonstrated offline.

---

## What the agent does:

1. Receives the inquiry and cleans it.
2. Classifies it as **billing**, **technical**, **shipping**, **general**, or **complaint**.
3. If the message is urgent, and the urgency is not negated, sends it to a human handoff while keeping the department (category) it detected.
4. Otherwise opens the matching desk.
5. The desk calls a deterministic tool and writes the action and the reply.
6. Returns the final state, including a step-by-step trace.

Example

| Customer inquiry | Path |
| --- | --- |
| I was charged twice this month | billing |
| The app crashes when I open it | technical |
| What are your opening hours? | general |
| This is unacceptable, worst service ever | complaint |
| My refund failed with an error | billing |
| I can’t log in to pay my invoice | technical |
| Where is my package? Tracking ORD-100 shows it was shipped | shipping |
| Urgent: my payment failed and I need access now | escalate, category stays billing |

---

## What type of Concepts is used : 

The lecture distinguishes a fixed workflow from an agentic system: the next step is chosen at runtime from the current state. This project is one agent, one shared state, and one graph. Conditional edges make that choice.

```mermaid
flowchart LR
    START((START)) --> INPUT((input))
    INPUT -->|valid| TRIAGE((triage))
    INPUT -->|empty| OUTPUT((output))
    TRIAGE -->|urgent| ESC((escalate))
    TRIAGE -->|category| DESK((one desk))
    ESC --> OUTPUT
    DESK --> OUTPUT
    OUTPUT --> END((END))
```

| Ideas | Where they're applied |
| --- | --- |
| Perceive | `nodes/input.py` reads the message and starts the state |
| Reason | `nodes/triage.py` scores evidence and decides the department and the urgency |
| Plan | `graph.py` reads the state and returns the name of the next node |
| Act | A desk node calls a tool and writes the reply |
| Observe | Every tool returns `status` and `result`. The trace records what happened |
| Short-term memory | `TriageState` in `state.py`. Nodes return only the fields they change. `trace` appends with `operator.add` |
| Tools | `tools.py`. Local lookups for info, articles, orders, invoices, customers, carrier alerts, and tickets |
| Environment | The customer message comes in. The reply and the trace go out. The tables in `tools.py` are the simulated company systems |
| Conditional execution | `after_input()` and `route()` are the routers on the dashed arrows |
| Termination | Every path reaches `output`, then `END`. There is no open loop |
| Evaluation | `pytest` runs fixed inputs and checks the final state and the node path |

**ReAct** The triage trace is the thought (`'charged' gives billing +3`, then `chose billing`). The desk’s tool call is the action. The tool dict is the observation. `output` finishes the lap. Rules and similarity stand in for an LLM thought, which is the approach this assignment allows. The graph does one lap per message.

**One agent.** Billing, technical, shipping, general, complaint, and escalate are specialist nodes in the same graph. They share `TriageState`. One router decides. They are not separate agents negotiating a handoff.

### How classification works

`rules.py` holds weighted phrases. Triage matches the longest phrase first, so `opening hours` does not also score `hours`. A negator (`not`, `no`, `never`, `non`) in the two words before a phrase suppresses that phrase. `I received no refund` still scores billing, because `no refund` is itself a phrase. On a tie, priority is complaint, then billing, shipping, technical, and general.

If no phrase scores any points, `classifier.py` is the fallback. It is an offline TF-IDF model with word n-grams and character n-grams, compared to a small set of prototype sentences by cosine similarity. A department at or above 0.22 receives `similarity × 4` as its score. No network call is made.

`beliefs.py` then records three short-term beliefs: topic, emotion, and urgency. Each has a strength and a confidence. Confidence uses a PLN-style count, `0.5n / (1 + 0.5n)`, where `n` is how much evidence was seen. Emotion is detected with its own word list, so a furious customer with a delayed parcel can stay on shipping while the belief stores `furious`. The router itself reads `urgent` and `category`.

### How a desk acts

The desk does not classify again from scratch. It reads the message, calls the tool that fits, and writes `action` and `response`.

| Desk | What it can do |
| --- | --- |
| Billing | Refund review, duplicate-charge check, or account review. Looks up `INV-###`, searches the knowledge base, opens a billing ticket |
| Technical | Password-reset guidance from the knowledge base, or a tech ticket |
| Shipping | `ORD-###` status. A delayed or lost order also checks the carrier alert and opens a ticket |
| General | Opening hours, a knowledge-base answer, or a request for more detail |
| Complaint | Opens a complaint ticket and tells the customer a person will follow up |
| Escalate | Used only for urgency. Opens an `URGENT-<department>` ticket and keeps the detected category |

`nodes/helpers.py` checks the ticket tool. If `create_ticket` returns a non-ok status, the run stays on the same path, sets `status` to `degraded`, and sets `action` to `fallback_manual_queue`. An empty or whitespace message never reaches triage: `status` is `error` and the path is `input → output`.

---

## Project structure

```text
iCog-LangGraph-Triage/
├── main.py                 # runs the demo with app.stream(), accepts typed input
├── graph.py                # StateGraph: nodes, fixed edges, conditional edges
├── state.py                # TriageState, the shared short-term memory
├── rules.py                # phrase scores, prototypes, emotion words, urgency, thresholds
├── classifier.py           # TF-IDF + cosine similarity
├── beliefs.py              # emotion, PLN-style confidence, belief revision
├── tools.py                # simulated company tools
├── nodes/
│   ├── input.py            # validate and clean
│   ├── triage.py           # score, similarity, urgency, beliefs
│   ├── billing.py
│   ├── technical.py
│   ├── shipping.py
│   ├── general.py
│   ├── complaint.py
│   ├── escalate.py         # urgent human handoff
│   ├── helpers.py          # ticket creation and tool-failure fallback
│   └── output.py           # final trace line
├── test/
│   └── test_triage.py      # deterministic pytest suite
├── docs/
│     └── demo_output.md
└── requirements.txt
```

---

## Setup and run

Python 3.11 or newer.

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python main.py
```

**macOS or Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python main.py
```

`python main.py` prints the prepared inquiries with the node path, category, action, reply, and trace, then waits:

```text
Type your own message, or press Enter to quit.
>
```

Press Enter on an empty line to exit.

**Tests**

```bash
pytest -v
```

The suite covers the required inquiries, the shipping desk, `app.stream()` paths, negated urgency, empty input, a failed ticket tool, unclear input (`banana`), contradictory input (`It is not broken, I just want a refund`), invoice and order tool chains, the similarity fallback, and belief updates. These are deterministic cases: same input, same path, same action.

---

## Design choices

- **Scores plus a priority order**, so a mixed message such as `My refund failed with an error` can mention both a refund and an error and still finish on one desk, with every contributing phrase written to the trace.
- **Longest phrase first**, so a specific phrase is not double-counted as the shorter words inside it.
- **A separate escalate node**, so urgency is visible in the path and the department is still stored on the state.
- **Tools return a status**, so a down ticketing system is a result the agent can observe, not an uncaught crash.
- **LangGraph rather than one long script**, so state, node work, and routing stay separate, and `app.stream()` can show the path.

---

## Known limits

- Unseen wording, slang, and typos can fall through to general, or to a weak similarity match. The phrase list and the prototype sentences are small on purpose.
- Negation looks at the two words immediately before a phrase. `This is not urgent` is ignored. A longer sentence such as `I do not think this is really urgent` can still count as urgent.
- One message goes to one desk.
- Ticket numbers increase inside one running process (`BILLING-001`, then `BILLING-002`). Starting the program again starts the counts over. The tables in `tools.py` are in memory.

---

## Later implementations

The following assignment extensions are natural next steps. This submission is the single-agent graph above.

- **AtomSpace long-term memory through MeTTa.** Beliefs are computed for the current run. A later version can store them in an AtomSpace so a returning customer is remembered.
- **Persistence and checkpoints.** A LangGraph checkpointer can pause a run and resume it after a failure. `compile()` currently starts fresh each call.
- **Multi-agent handoffs.** The desks can become separate agents under a supervisor once their tools and instructions need to diverge further.
- **Dynamic replanning.** A later loop can build a new plan when a tool fails repeatedly. Today a failed ticket tool degrades gracefully and the run ends.
