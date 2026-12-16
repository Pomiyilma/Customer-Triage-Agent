import re
from typing import Callable

from rules import EMOTION_RULES

EMOTION_RANK = {"calm": 0, "confused": 1, "frustrated": 2, "furious": 3}


def pln_confidence(evidence_count: float, k: float = 0.5) -> float:
    """Map evidence count to PLN-style confidence in [0.0, 1.0)."""
    if evidence_count <= 0:
        return 0.0
    return round((k * evidence_count) / (1.0 + k * evidence_count), 3)


def detect_emotion(
    text: str,
    is_negated_fn: Callable[[str, int], bool],
    trace: list[str],
) -> tuple[str, float, int]:
    """Detect customer emotion/tone independently of department category."""
    best_emotion = "calm"
    best_strength = 0.15
    hits = 0

    for phrase in sorted(EMOTION_RULES, key=len, reverse=True):
        match = re.search(rf"\b{re.escape(phrase)}\b", text)
        if not match:
            continue
        if is_negated_fn(text, match.start()):
            trace.append(f"beliefs: ignored emotion '{phrase}' (negated)")
            continue
        emotion_label, strength = EMOTION_RULES[phrase]
        hits += 1
        if (
            EMOTION_RANK[emotion_label] > EMOTION_RANK[best_emotion]
            or (emotion_label == best_emotion and strength > best_strength)
        ):
            best_emotion = emotion_label
            best_strength = strength

    if hits > 0:
        trace.append(f"beliefs: emotion='{best_emotion}' (strength={best_strength:.2f})")
    return best_emotion, round(best_strength, 3), hits


def build_beliefs(
    best_category: str,
    scores: dict[str, float],
    evidence_count: float,
    emotion: str,
    emotion_strength: float,
    emotion_hits: int,
    urgent: bool,
    urgency_negated: bool,
    negated_categories: set[str],
    customer_profile: dict | None,
    trace: list[str],
) -> dict:
    """Construct and revise (strength, confidence) beliefs for topic, emotion, and urgency."""
    best_score = float(scores.get(best_category, 0.0))
    total_score = sum(float(v) for v in scores.values())

    if best_score <= 0:
        topic_strength = 0.20
        topic_confidence = 0.10
    else:
        dominance = best_score / max(total_score, 4.0)
        topic_strength = round(min(0.99, max(0.35, dominance)), 3)
        topic_confidence = pln_confidence(evidence_count)

    emotion_confidence = pln_confidence(emotion_hits if emotion_hits > 0 else 0.5)

    urgency_strength = 0.90 if urgent else 0.15
    urgency_evidence = 2.0 if urgent else 0.5
    revisions: list[str] = []

    if negated_categories:
        cats = ", ".join(sorted(negated_categories))
        revisions.append(f"lowered belief in [{cats}] due to negation")

    if urgency_negated:
        urgency_strength = 0.05
        urgency_evidence += 1.0
        revisions.append("revised urgency down to 0.05 (explicitly negated)")
    elif emotion == "furious" and not urgent:
        urgency_strength = round(max(urgency_strength, 0.55), 3)
        revisions.append("elevated urgency risk due to furious emotion")

    if customer_profile:
        tier = customer_profile.get("tier", "standard")
        past = int(customer_profile.get("past_tickets", 0))
        if tier == "vip" or past >= 2:
            urgency_strength = round(min(0.95, urgency_strength + 0.15), 3)
            urgency_evidence += 1.0
            msg = f"applied customer prior ({tier}, past_tickets={past}) to urgency belief"
            revisions.append(msg)
            trace.append(f"beliefs: {msg}")

    return {
        "topic": {
            "label": best_category,
            "strength": topic_strength,
            "confidence": topic_confidence,
        },
        "emotion": {
            "label": emotion,
            "strength": emotion_strength,
            "confidence": emotion_confidence,
        },
        "urgency": {
            "active": urgent,
            "strength": round(urgency_strength, 3),
            "confidence": pln_confidence(urgency_evidence),
        },
        "revisions": revisions,
    }
