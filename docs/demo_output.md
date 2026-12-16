# Customer Service Triage Agent

One customer message enters a LangGraph. The graph reads a shared state, chooses the next node at runtime, calls a local tool, and leaves with a reply. No LLM and no paid API.

---

## 1. The graph

Nodes are circles. A solid arrow always runs. A dashed arrow is a choice made from state. Gold is the shared state.

```mermaid
flowchart TD
    START((START)) --> INPUT((input))
    INPUT -.->|"status is error"| OUTPUT((output))
    INPUT -.->|"status is ok"| TRIAGE((triage))

    TRIAGE -.->|"urgent is true"| ESCALATE((escalate))
    TRIAGE -.->|"category billing"| BILLING((billing))
    TRIAGE -.->|"category technical"| TECHNICAL((technical))
    TRIAGE -.->|"category shipping"| SHIPPING((shipping))
    TRIAGE -.->|"category general"| GENERAL((general))
    TRIAGE -.->|"category complaint"| COMPLAINT((complaint))

    ESCALATE --> OUTPUT
    BILLING --> OUTPUT
    TECHNICAL --> OUTPUT
    SHIPPING --> OUTPUT
    GENERAL --> OUTPUT
    COMPLAINT --> OUTPUT
    OUTPUT --> END((END))

    STATE[(TriageState)]
    INPUT <-.-> STATE
    TRIAGE <-.-> STATE
    ESCALATE <-.-> STATE
    BILLING <-.-> STATE
    TECHNICAL <-.-> STATE
    SHIPPING <-.-> STATE
    GENERAL <-.-> STATE
    COMPLAINT <-.-> STATE
    OUTPUT <-.-> STATE

    classDef entry fill:#0f172a,color:#f8fafc,stroke:#38bdf8,stroke-width:2px;
    classDef core fill:#1e3a8a,color:#f8fafc,stroke:#93c5fd,stroke-width:2px;
    classDef desk fill:#065f46,color:#ecfdf5,stroke:#34d399,stroke-width:2px;
    classDef hot fill:#991b1b,color:#fef2f2,stroke:#f87171,stroke-width:2px;
    classDef memory fill:#78350f,color:#fffbeb,stroke:#fbbf24,stroke-width:2px;

    class START,END entry;
    class INPUT,TRIAGE,OUTPUT core;
    class BILLING,TECHNICAL,SHIPPING,GENERAL,COMPLAINT desk;
    class ESCALATE hot;
    class STATE memory;
```

| Color | Meaning |
| --- | --- |
| Slate | Entry and exit |
| Blue | Nodes that always sit on the spine: clean, decide, finish |
| Green | One department desk |
| Red | Urgent handoff. The desk circle does not run |
| Gold | The one state object every circle reads and updates |

### How a run moves

1. **START** hands the graph `message` and an empty `trace`.
2. **input** cleans the text. An empty message sets `status` to `error` and the dashed arrow skips everything else.
3. **triage** scores the words, picks one `category`, and sets `urgent`.
4. **route()** reads that state and returns one circle name. Urgent wins. Otherwise the category name is the next circle.
5. That circle calls a local tool and writes `action` plus `response`.
6. **output** appends one trace line. **END** returns the whole state.

### The state object

`TriageState` in `state.py` is the short-term memory of this run. A node returns only the fields it changes. `trace` is special: `operator.add` appends lines instead of replacing the list.

| Field | What it holds | Who writes it |
| --- | --- | --- |
| `message` | The inquiry | input |
| `customer_id` | Optional id, uppercased | input, if the caller passed one |
| `category` | billing, technical, shipping, general, complaint, or invalid | triage, or input on an empty message |
| `urgent` | True only for a non-negated urgent phrase | triage |
| `emotion` | calm, confused, frustrated, or furious | triage |
| `confidence` | 0.00–1.00 from how much evidence was counted | triage |
| `scores` | Points per department | triage |
| `beliefs` | topic, emotion, and urgency, each with strength and confidence | triage |
| `status` | ok, degraded, or error | input, or the desk |
| `action` | Name of the step the desk took | the desk, or input on an empty message |
| `response` | The sentence the customer sees | the desk, or input on an empty message |
| `trace` | The "why" lines, appended at each node | every node |

`route()` uses two of these fields: `urgent`, then `category`. Emotion, confidence, and beliefs are recorded on the state. They do not pick the next circle.

### Agentic pieces, in this graph

```mermaid
flowchart LR
    R((Reason)) --> P((Plan))
    P --> M((Memory))
    M --> T((Tools))
    T --> E((Environment))

    classDef piece fill:#1e3a8a,color:#f8fafc,stroke:#93c5fd,stroke-width:2px;
    class R,P,M,T,E piece;
```

| Piece | Where it lives here |
| --- | --- |
| Reason | `triage` interprets the message and writes what it believes |
| Plan | `after_input()` and `route()` choose the next node from state. The plan is one next step, chosen when that node finishes |
| Memory | `TriageState` for this run. The trace is the running log. Nothing is stored for a later run |
| Tools | `tools.py`: info, knowledge base, orders, invoices, carrier alerts, customers, tickets. Each returns `status` and `result` |
| Environment | The customer message comes in. The reply, the ticket, and the trace go out |

### One ReAct lap

ReAct is a thought, then an action, then an observation. In this project the thought is rule scores and similarity, written into `trace`. There is one lap. No arrow goes back to triage.

```mermaid
flowchart LR
    PER((Perceive<br/>input)) --> THO((Thought<br/>triage))
    THO --> ACT((Act<br/>one desk tool))
    ACT --> OBS((Observe<br/>status and result))
    OBS --> FIN((Finish<br/>output))

    classDef lap fill:#1e3a8a,color:#f8fafc,stroke:#93c5fd,stroke-width:2px;
    class PER,THO,ACT,OBS,FIN lap;
```

Example thought from a real trace: `'charged' gives billing +3`, then `'twice' gives billing +1`, then `chose billing`. The action is `search_kb` and `create_ticket`. The observation is `status: ok` and a ticket id. Finish stamps `output: finished`.

---

## 2. The engines

Each circle is a function. The files in `nodes/` are those functions. `graph.py` only wires them. `main.py` watches the run with `app.stream()` and prints each update.

```mermaid
flowchart LR
    MSG["typed message"] --> RUN["main.py<br/>app.stream"]
    RUN --> G["graph.py<br/>build_graph"]
    G --> IN["nodes/input.py"]
    IN --> TR["nodes/triage.py"]
    TR --> DESK["one desk file"]
    DESK --> OUT["nodes/output.py"]
    OUT --> REPLY["reply + trace"]

    RULES["rules.py"] -.-> TR
    CLF["classifier.py"] -.-> TR
    BEL["beliefs.py"] -.-> TR
    TOOLS["tools.py"] -.-> DESK
    HELP["nodes/helpers.py"] -.-> DESK

    classDef file fill:#1e3a8a,color:#f8fafc,stroke:#93c5fd,stroke-width:2px;
    classDef side fill:#78350f,color:#fffbeb,stroke:#fbbf24,stroke-width:2px;
    classDef io fill:#0f172a,color:#f8fafc,stroke:#38bdf8,stroke-width:2px;
    class MSG,REPLY io;
    class RUN,G,IN,TR,DESK,OUT file;
    class RULES,CLF,BEL,TOOLS,HELP side;
```

### `nodes/input.py` — clean the message

```mermaid
flowchart TD
    RAW["raw message"] --> CLEAN["collapse whitespace<br/>uppercase customer_id"]
    CLEAN --> EMPTY{"any characters left?"}
    EMPTY -->|"no"| ERR["status error<br/>category invalid<br/>action request_valid_input<br/>skip to output"]
    EMPTY -->|"yes"| OK["status ok<br/>category cleared<br/>trace: cleaned the message"]

    classDef io fill:#0f172a,color:#f8fafc,stroke:#38bdf8,stroke-width:2px;
    classDef good fill:#065f46,color:#ecfdf5,stroke:#34d399,stroke-width:2px;
    classDef bad fill:#991b1b,color:#fef2f2,stroke:#f87171,stroke-width:2px;
    class RAW io;
    class OK good;
    class ERR bad;
```

`graph.py` / `after_input()`: error goes to **output**. Anything else goes to **triage**.

### `nodes/triage.py` — the deciding engine

```mermaid
flowchart TD
    TEXT["message"] --> NORM["lowercase<br/>can't becomes cannot<br/>keep letters only"]
    NORM --> RULE["rules.py phrases<br/>longest phrase first<br/>one span cannot score twice"]
    RULE --> NEG{"not / no / never / non<br/>in the previous two words?"}
    NEG -->|"yes"| DROP["drop that phrase<br/>remember the department"]
    NEG -->|"no"| PTS["add that phrase's points"]
    PTS --> ANY{"any points at all?"}
    DROP --> ANY
    ANY -->|"no"| SIM["classifier.py<br/>TF-IDF cosine vs prototype sentences"]
    SIM --> GATE{"similarity at least 0.22?"}
    GATE -->|"yes"| BOOST["add similarity × 4<br/>unless that department was negated"]
    GATE -->|"no"| ZERO["leave the score at 0"]
    ANY -->|"yes"| HOLD["keep the rule points<br/>similarity can only confirm the winner"]
    BOOST --> PICK["highest score<br/>tie follows complaint, billing, shipping, technical, general"]
    HOLD --> PICK
    ZERO --> PICK
    PICK --> FALL{"winning score is 0?"}
    FALL -->|"yes"| GEN["category = general"]
    FALL -->|"no"| CAT["category = winner"]
    GEN --> URG["urgent / asap / emergency / immediately<br/>same two-word negation check"]
    CAT --> URG
    URG --> EMO["beliefs.py emotion words<br/>separate from the department"]
    EMO --> BEL["beliefs: topic, emotion, urgency<br/>confidence = 0.5n / (1 + 0.5n)"]
    BEL --> WRITE["write category, urgent, emotion,<br/>confidence, scores, beliefs, trace"]

    classDef engine fill:#1e3a8a,color:#f8fafc,stroke:#93c5fd,stroke-width:2px;
    classDef side fill:#78350f,color:#fffbeb,stroke:#fbbf24,stroke-width:2px;
    classDef good fill:#065f46,color:#ecfdf5,stroke:#34d399,stroke-width:2px;
    class NORM,RULE,PTS,ANY,PICK,FALL,URG,WRITE engine;
    class SIM,BOOST,EMO,BEL side;
    class CAT,GEN good;
```

`graph.py` / `route()`: if `urgent` is true, the next node is **escalate**. Otherwise the next node is the `category` string.

### Desk engines — `action` and `response`

```mermaid
flowchart TD
    INMSG["message + category"] --> WHICH{"which file runs?"}

    WHICH --> BILL["nodes/billing.py"]
    BILL --> B1{"text contains refund?"}
    B1 -->|"yes"| BREF["action review_refund"]
    B1 -->|"no, contains twice"| BTW["action check_duplicate_charge"]
    B1 -->|"otherwise"| BACC["action review_account"]
    BREF --> BTOOL["INV-### lookup, then search_kb,<br/>then a billing ticket"]
    BTW --> BTOOL
    BACC --> BTOOL

    WHICH --> TECH["nodes/technical.py"]
    TECH --> T1{"login or password?"}
    T1 -->|"yes"| TKB["action help_with_login<br/>KB answer, no ticket"]
    T1 -->|"no"| TTIX["action open_tech_ticket<br/>team tech"]

    WHICH --> SHIP["nodes/shipping.py"]
    SHIP --> S1{"ORD-### in the message?"}
    S1 -->|"known, in transit or delivered"| SSTAT["action share_tracking_status<br/>no ticket"]
    S1 -->|"known, delayed or lost"| SALERT["carrier alert + shipping ticket<br/>action investigate_delivery_issue"]
    S1 -->|"id not in the table"| SMISS["shipping ticket<br/>action investigate_missing_order"]
    S1 -->|"no id, delay words"| SDELAY["carrier alert + shipping ticket"]
    S1 -->|"no id, no delay words"| SPOL["action share_shipping_info<br/>the 3–5 day policy"]

    WHICH --> GENN["nodes/general.py"]
    GENN --> G1{"text contains hours?"}
    G1 -->|"yes"| GH["action share_information<br/>Mon–Fri 9:00–17:00"]
    G1 -->|"no, KB hits"| GKB["action share_information<br/>article answer"]
    G1 -->|"no hit"| GASK["action ask_for_details"]

    WHICH --> COMP["nodes/complaint.py"]
    COMP --> CTIX["complaint ticket<br/>action escalate_to_human"]

    WHICH --> ESC["nodes/escalate.py<br/>only when urgent"]
    ESC --> ETIX["ticket team urgent-category<br/>action escalate_to_human<br/>category left as it was"]

    classDef desk fill:#065f46,color:#ecfdf5,stroke:#34d399,stroke-width:2px;
    classDef hot fill:#991b1b,color:#fef2f2,stroke:#f87171,stroke-width:2px;
    classDef io fill:#0f172a,color:#f8fafc,stroke:#38bdf8,stroke-width:2px;
    class INMSG io;
    class BILL,BREF,BTW,BACC,BTOOL,TECH,TKB,TTIX,SHIP,SSTAT,SALERT,SMISS,SDELAY,SPOL,GENN,GH,GKB,GASK,COMP,CTIX desk;
    class ESC,ETIX hot;
```

`nodes/helpers.py` / `open_ticket_or_fallback()` sits under every ticket arrow. `tools.create_ticket` returns `ok`: the reply includes the ticket id and `status` stays `ok`. It returns anything else: `status` becomes `degraded`, `action` becomes `fallback_manual_queue`, and the reply says the request was queued by hand.

`nodes/output.py` adds `output: finished` to the trace and does not change the reply.

### One message, field by field

Customer: **I was charged twice this month**

| After this node | Fields that changed |
| --- | --- |
| input | `status=ok`, trace `cleaned the message` |
| triage | `category=billing`, `scores` billing 4 from charged +3 and twice +1, `urgent=false`, `emotion=calm`, `confidence=0.6`, trace lists each phrase and `chose billing` |
| billing | `action=check_duplicate_charge`, `status=ok`, KB-02 answer appended, reply ends with a `BILLING-` ticket |
| output | trace gains `output: finished` |

Path: `input → triage → billing → output`

The same sentence also prints `semantic confirms billing (sim=1.00)` because that exact sentence is one of the prototype lines in `rules.py`. The points already selected billing. The similarity line confirms. It does not add those points again.

---

## 3. Distinct path shapes

Solid arrows are fixed edges. Dashed arrows are the runtime choice. Each shape is a real run through this code.

```mermaid
flowchart LR
    subgraph P1["1. Points choose a desk, then a ticket"]
        direction LR
        A1((START)) --> A2((input)) --> A3((triage))
        A3 -.-> A4((billing)) --> A5((output)) --> A6((END))
    end

    subgraph P2["2. No points, similarity chooses the desk"]
        direction LR
        B1((START)) --> B2((input)) --> B3((triage))
        B3 -.-> B4((billing)) --> B5((output)) --> B6((END))
    end

    subgraph P3["3. Urgent skips the desk"]
        direction LR
        C1((START)) --> C2((input)) --> C3((triage))
        C3 -.-> C4((escalate)) --> C5((output)) --> C6((END))
    end

    subgraph P4["4. A record answers, no new ticket"]
        direction LR
        D1((START)) --> D2((input)) --> D3((triage))
        D3 -.-> D4((shipping)) --> D5((output)) --> D6((END))
    end

    subgraph P5["5. Negation drops a hit, the desk still runs"]
        direction LR
        E1((START)) --> E2((input)) --> E3((triage))
        E3 -.-> E4((general)) --> E5((output)) --> E6((END))
    end

    classDef entry fill:#0f172a,color:#f8fafc,stroke:#38bdf8,stroke-width:2px;
    classDef core fill:#1e3a8a,color:#f8fafc,stroke:#93c5fd,stroke-width:2px;
    classDef desk fill:#065f46,color:#ecfdf5,stroke:#34d399,stroke-width:2px;
    classDef hot fill:#991b1b,color:#fef2f2,stroke:#f87171,stroke-width:2px;

    class A1,A6,B1,B6,C1,C6,D1,D6,E1,E6 entry;
    class A2,A3,A5,B2,B3,B5,C2,C3,C5,D2,D3,D5,E2,E3,E5 core;
    class A4,B4,D4,E4 desk;
    class C4 hot;
```

### 1. Points choose a desk, then a ticket

**I was charged twice this month**

`charged` +3 and `twice` +1. Winner: billing. The billing engine sees `twice`, looks up the knowledge base, and opens a billing ticket.

- Path: `input → triage → billing → output`
- Action: `check_duplicate_charge`
- Reply includes the duplicate-charge article and a `BILLING-` reference

Same shape, other desks: **The app crashes when I open it** → technical → `open_tech_ticket`. **This is unacceptable, worst service ever** → complaint → `escalate_to_human`.

### 2. No points, similarity chooses the desk

**They took an extra debit from my card**

No phrase in `RULES` matches. `classifier.py` scores billing at similarity 0.55, above 0.22, so triage adds `0.55 × 4 = 2.18` and chooses billing. The billing engine does not see `refund` or `twice`, so the action is the general billing review.

- Path: `input → triage → billing → output`
- Trace: `semantic 'billing' +2.18 (sim=0.55)` then `chose billing`
- Action: `review_account`
- Reply: `We will review your billing.` plus a `BILLING-` reference

The graph shape matches path 1. The engine inside triage is the other branch: prototypes instead of points.

### 3. Urgent skips the desk

**Urgent: I was charged twice on my card**

Triage still scores billing and keeps `category=billing`. It also sets `urgent=true`. `route()` returns `escalate`. `billing.py` never runs. The ticket team is `urgent-billing`.

- Path: `input → triage → escalate → output`
- Action: `escalate_to_human`
- Reply: marked urgent, escalated to a billing specialist, reference starts with `URGENT-BILLING-`

`ASAP` with no department words takes this same red path with `category=general`.

### 4. A record answers, and no ticket is opened

**Where is my package? Tracking ORD-100 shows it was shipped**

Points select shipping (`tracking`, `package`, `shipped`). The shipping engine finds `ORD-100`, reads `in_transit`, and returns that summary. A healthy in-transit order does not open a ticket.

- Path: `input → triage → shipping → output`
- Action: `share_tracking_status`
- Reply: `Order ORD-100 status: In transit - expected delivery tomorrow.`

Two cousins of this shape:

- **What are your opening hours?** → general → `lookup_info("hours")` → `share_information`. No ticket.
- **I can’t log in to pay my invoice** → technical, because `cannot log in` outscores `invoice`. Login help returns the password-reset line and does not open a ticket.

The delayed cousin does open a ticket: **Check my delayed package ORD-200** → `lookup_order` sees `delayed` → carrier alert → `investigate_delivery_issue` → a `SHIPPING-` ticket. Same circles as this path. The shipping engine takes its delayed branch.

### 5. Negation drops a hit, then a desk still runs

**This is not urgent, what are your opening hours?**

`urgent` is in the phrase list, and `not` sits in the two words in front of it, so urgency is ignored. `opening hours` scores general. The red escalate circle does not run. Beliefs record urgency strength `0.05`.

- Path: `input → triage → general → output`
- `urgent=false`
- Action: `share_information`
- Reply: `We are open Monday to Friday, 9:00 to 17:00.`
- Trace: `ignored 'urgent' (negated)`

Topic negation uses the same engine: **It is not broken, I just want a refund** drops `broken`, keeps `refund`, and goes to billing with `review_refund`.

The negation window is those two words. **I do not think this is really urgent, what are your opening hours?** still escalates, because the words immediately before `urgent` are `is really`.

### Two other exits, same drawing style

Empty message, **three spaces**: `input` sets `status=error` and `category=invalid`. Path is `input → output`. Action `request_valid_input`. Triage never runs.

If `create_ticket` returns `status=error` on a normal billing run, the circles stay `input → triage → billing → output`. The helper writes `status=degraded` and `action=fallback_manual_queue`, and the reply says the request was queued for a person.