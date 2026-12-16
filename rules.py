# phrase -> points, high = stronger evidence  (how strongly connected is the phrase with the category)
# Longer phrases are matched before shorter ones so multi-word signals are not double-counted

#dictionary of dictionary
RULES = {   #in each 5 category: what phrases are in there AND what their weight/score is   
    "billing": {
        "no refund": 3, "charged": 3, "charge": 3, "refund": 3,
        "invoice": 2, "payment": 2, "pay": 1, "bill": 2, "billed": 2,
        "twice": 1, "money": 2,
    },
    "technical": {
        "could not log in": 4, "cannot log in": 4, "cannot login": 4,
        "not working": 3, "log in": 4, "login": 4,
        "crash": 3, "crashes": 3, "crashed": 3, "error": 2, "bug": 2,
        "password": 2, "broken": 3, "freezes": 3,
    },
    "shipping": {
        "not delivered": 3, "never arrived": 3, "shipping": 3,
        "delivery": 3, "delivered": 3, "package": 3, "parcel": 3,
        "tracking": 3, "track": 2, "shipped": 3, "delayed": 3,
        "courier": 3, "arrived": 2, "order": 1,
    },
    "general": {
        "opening hours": 3, "hours": 2, "where": 1, "location": 2,
        "contact": 2, "information": 2,
    },
    "complaint": {
        "unacceptable": 4, "worst": 4, "terrible": 3, "angry": 3,
        "disappointed": 3, "complaint": 3, "rude": 3, "furious": 4,
    },
}

# IF TIE = THIS IS THE ORDER
PRIORITY = ["complaint", "billing", "shipping", "technical", "general"]

NEGATORS = {"not", "no", "never", "non"}

URGENT_PHRASES = {"urgent", "urgently", "asap", "emergency", "immediately"}
