# Simulated local company systems (zero external APIs).
# Every tool returns a structured dict: {"status": "ok" | "empty" | "error", "result": ...}

INFO = {  #small FAQ, sticky note
    "hours": "We are open Monday to Friday, 9:00 to 17:00.",
    "shipping": "Standard shipping takes 3-5 business days; express takes 1-2 business days.",
    "contact": "Reach support via this portal or call 0909090909 during business hours.",
    "location": "Our main office is located at Megenagna.",
} 

KB_ARTICLES = [  #Knowledge base, Rule book
    { 
        "id": "KB-01",
        "topic": "refund_policy",
        "keywords": {"refund", "money", "return", "credited", "failed"},
        "answer": "Approved refunds are processed back to the original payment method within 5-7 business days.",
    },
    {
        "id": "KB-02",
        "topic": "duplicate_charge",
        "keywords": {"charged", "twice", "duplicate", "double", "billing"},
        "answer": "Duplicate authorizations usually drop within 48 hours; confirmed double charges are refunded automatically.",
    },
    {
        "id": "KB-03",
        "topic": "login_help",
        "keywords": {"login", "log", "password", "reset", "locked", "access"},
        "answer": "Please try resetting your password. Did that work?",
    },
    {
        "id": "KB-04",
        "topic": "shipping_sla",
        "keywords": {"shipping", "delivery", "package", "delayed", "arrived", "tracking"},
        "answer": "Standard shipping takes 3-5 business days; delayed orders past 7 days qualify for a carrier trace.",
    },
    {
        "id": "KB-05",
        "topic": "contact_location",
        "keywords": {"contact", "location", "where", "phone", "address", "office"},
        "answer": "Our main office is at Megenagna, open Mon-Fri 9:00-17:00.",
    },
]

ORDERS = {
    "ORD-100": {"state": "in_transit", "summary": "In transit - expected delivery tomorrow."},
    "ORD-200": {"state": "delayed", "summary": "Delayed at sorting hub - carrier update pending."},
    "ORD-300": {"state": "delivered", "summary": "Delivered to front desk yesterday at 14:15."},
    "ORD-400": {"state": "lost", "summary": "Package marked lost in transit - replacement eligible."},
}

INVOICES = { #cash register
    "INV-100": {"state": "duplicate_charge", "summary": "Duplicate charge of $49.00 detected on INV-100."},
    "INV-200": {"state": "refund_failed", "summary": "Refund attempt on INV-200 failed at card gateway."},
    "INV-300": {"state": "paid", "summary": "INV-300 is settled in full ($29.00)."},
}

CUSTOMERS = {  
    "CUST-1": {"name": "Amina", "tier": "vip", "past_tickets": 2},
    "CUST-2": {"name": "Dawit", "tier": "standard", "past_tickets": 0},
}

CARRIER_ALERTS = [  #why it's delayed for shipping. / alert
    "Regional weather delay affecting central sorting hub (1-2 extra days).",
]

TICKETS: list[dict] = []
_TICKET_COUNTERS: dict[str, int] = {}


def lookup_info(topic: str) -> dict:  #look up static company info for an exact topic key
    if topic in INFO:
        return {"status": "ok", "result": INFO[topic]}
    return {"status": "empty", "result": ""}


def search_kb(query: str) -> dict: #search local knowledge base articles by keyword overlap
    if not isinstance(query, str) or not query.strip():
        return {"status": "error", "result": "", "hits": []}

    words = {w.strip(".,?!:;\"'").lower() for w in query.split()}
    scored = []
    for article in KB_ARTICLES:
        overlap = len(words & article["keywords"])
        if overlap > 0:
            scored.append((overlap, article))

    if not scored:
        return {"status": "empty", "result": "", "hits": []}

    scored.sort(key=lambda item: item[0], reverse=True)
    hits = [item[1] for item in scored]
    return {"status": "ok", "result": hits[0]["answer"], "hits": hits}


def lookup_order(order_id: str) -> dict: #look up simulated shipping status by order ID
    if not order_id:
        return {"status": "empty", "result": "", "order_state": ""}
    normalized = order_id.upper()
    if normalized in ORDERS:
        record = ORDERS[normalized]
        return {
            "status": "ok",
            "result": record["summary"],
            "order_state": record["state"],
        }
    return {"status": "empty", "result": "", "order_state": ""}


def check_carrier_alerts() -> dict: #check active carrier disruption alerts
    if not CARRIER_ALERTS:
        return {"status": "empty", "result": ""}
    return {"status": "ok", "result": CARRIER_ALERTS[0]}


def lookup_invoice(invoice_id: str) -> dict: #lookup simulated invoice status by invoice ID
    if not invoice_id:
        return {"status": "empty", "result": "", "invoice_state": ""}
    normalized = invoice_id.upper()
    if normalized in INVOICES:
        record = INVOICES[normalized]
        return {
            "status": "ok",
            "result": record["summary"],
            "invoice_state": record["state"],
        }
    return {"status": "empty", "result": "", "invoice_state": ""}


def lookup_customer(customer_id: str) -> dict: #look up simulated customer profile and past ticket count
    if not customer_id:
        return {"status": "empty", "result": {}}
    normalized = customer_id.upper()
    if normalized in CUSTOMERS:
        return {"status": "ok", "result": CUSTOMERS[normalized]}
    return {"status": "empty", "result": {}}


def create_ticket(team: str) -> dict: #create and record a sequential support ticket for the target team
    if not team or not team.strip():
        return {"status": "error", "result": "Missing team name"}
    key = team.strip().upper()
    _TICKET_COUNTERS[key] = _TICKET_COUNTERS.get(key, 0) + 1
    ticket_id = f"{key}-{_TICKET_COUNTERS[key]:03d}"
    TICKETS.append({"id": ticket_id, "team": key, "status": "open"})
    return {"status": "ok", "result": ticket_id}
