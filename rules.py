# phrase -> points, high = stronger evidence (how strongly connected is the phrase with the category)
# Longer phrases are matched before shorter ones so multi-word signals are not double-counted

RULES = {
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

# Prototype sentences per category for offline TF-IDF + cosine similarity (no LLM APIs).
INTENT_EXAMPLES = {
    "billing": [
        "I was charged twice this month",
        "I got double debited on my bank statement",
        "There is an extra unexpected fee on my card",
        "My refund failed and I want my money back",
        "Where can I download my monthly receipt and invoice",
        "Please reverse this overcharge on my subscription",
    ],
    "technical": [
        "The app crashes whenever I open it",
        "I am unable to sign in to my dashboard",
        "The software freezes and shows a server fault",
        "Resetting my passcode does not let me enter",
        "Your website threw an unexpected bug on startup",
        "Two factor authentication code is not arriving",
    ],
    "shipping": [
        "Where is my package and tracking number",
        "My parcel has been delayed and never arrived",
        "The courier delivered my box to the wrong address",
        "My item arrived damaged inside the carton",
        "How long does express courier postage take",
        "Tracking link has not updated in five days",
    ],
    "general": [
        "What are your opening hours today",
        "Where is your main office located",
        "How can I contact customer support by phone",
        "Can you share general company information",
        "What days of the week are your stores open",
    ],
    "complaint": [
        "This is unacceptable, worst service ever",
        "Your representative was rude and unhelpful",
        "I am disgusted and angry with this awful experience",
        "I want to file a formal service complaint",
        "Terrible support, nobody cares about customers",
    ],
}

# Separate emotion/tone lexicon: phrase -> (emotion_label, strength)
EMOTION_RULES = {
    "unacceptable": ("furious", 0.90),
    "furious": ("furious", 0.95),
    "worst": ("furious", 0.90),
    "disgusted": ("furious", 0.90),
    "rude": ("furious", 0.85),
    "angry": ("frustrated", 0.80),
    "frustrated": ("frustrated", 0.80),
    "terrible": ("frustrated", 0.80),
    "disappointed": ("frustrated", 0.70),
    "annoyed": ("frustrated", 0.65),
    "failed": ("frustrated", 0.55),
    "delayed": ("frustrated", 0.50),
    "crashes": ("frustrated", 0.55),
    "confused": ("confused", 0.65),
    "unclear": ("confused", 0.60),
    "help": ("confused", 0.45),
}

# IF TIE = THIS IS THE ORDER
PRIORITY = ["complaint", "billing", "shipping", "technical", "general"]

NEGATORS = {"not", "no", "never", "non"}

URGENT_PHRASES = {"urgent", "urgently", "asap", "emergency", "immediately"}

SEMANTIC_THRESHOLD = 0.22
SEMANTIC_SCALE = 4.0
