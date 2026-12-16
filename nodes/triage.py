import re

import tools
from beliefs import build_beliefs, detect_emotion
from classifier import semantic_scores
from rules import (
    NEGATORS,
    PRIORITY,
    RULES,
    SEMANTIC_SCALE,
    SEMANTIC_THRESHOLD,
    URGENT_PHRASES,
)
from state import TriageState


def normalize(text: str) -> str:
    """Lowercase text, expand contractions, and keep alphabetic words."""
    text = text.lower().replace("’", "'")
    text = text.replace("can't", "cannot").replace("n't", " not")
    return " ".join(re.findall(r"[a-z]+", text))


def is_negated(text: str, start: int) -> bool:
    """Return True if a negator appears in the two words immediately before start."""
    previous_two = text[:start].split()[-2:]
    return any(word in NEGATORS for word in previous_two)


def _overlaps(span: tuple[int, int], used_spans: list[tuple[int, int]]) -> bool:
    start, end = span
    return any(start < u_end and end > u_start for u_start, u_end in used_spans)


def _detect_urgency(text: str, trace: list[str]) -> tuple[bool, bool]:
    """Return (is_urgent, was_explicitly_negated)."""
    saw_negated = False
    for phrase in sorted(URGENT_PHRASES, key=len, reverse=True):
        match = re.search(rf"\b{re.escape(phrase)}\b", text)
        if not match:
            continue
        if is_negated(text, match.start()):
            trace.append(f"triage: ignored '{phrase}' (negated)")
            saw_negated = True
            continue
        trace.append(f"triage: detected urgency ('{phrase}')")
        return True, False
    return False, saw_negated


def triage_node(state: TriageState) -> dict:
    """Combine rules, TF-IDF cosine similarity, emotion detection, and belief revision."""
    text = normalize(state["message"])
    rule_scores = {name: 0.0 for name in PRIORITY}
    evidence_hits = 0.0
    negated_categories: set[str] = set()
    trace: list[str] = []
    used_spans: list[tuple[int, int]] = []

    ordered_rules = sorted(
        (
            (category, phrase, points)
            for category, phrases in RULES.items()
            for phrase, points in phrases.items()
        ),
        key=lambda item: len(item[1]),
        reverse=True,
    )

    for category, phrase, points in ordered_rules:
        pattern = rf"\b{re.escape(phrase)}\b"
        for match in re.finditer(pattern, text):
            if _overlaps(match.span(), used_spans):
                continue
            if is_negated(text, match.start()):
                trace.append(f"triage: ignored '{phrase}' (negated)")
                negated_categories.add(category)
                break
            rule_scores[category] += points
            evidence_hits += 1.0
            used_spans.append(match.span())
            trace.append(f"triage: '{phrase}' gives {category} +{points}")
            break

    scores = dict(rule_scores)
    sim_scores = semantic_scores(text)
    has_rule_hit = max(rule_scores.values()) > 0

    if not has_rule_hit:
        # Tier 2 fallback: no explicit rule matched, so TF-IDF cosine similarity routes unseen phrasing.
        for category, sim in sim_scores.items():
            if sim < SEMANTIC_THRESHOLD:
                continue
            if category in negated_categories:
                trace.append(f"triage: suppressed semantic '{category}' (negated)")
                continue
            boost = round(sim * SEMANTIC_SCALE, 2)
            scores[category] = boost
            evidence_hits += sim
            trace.append(f"triage: semantic '{category}' +{boost:.2f} (sim={sim:.2f})")

    # max() keeps the first of equal scores, so PRIORITY breaks ties.
    best = max(PRIORITY, key=lambda name: scores[name])
    if scores[best] == 0:
        best = "general"
        trace.append("triage: nothing matched, sending to general")
    else:
        if has_rule_hit and sim_scores.get(best, 0.0) >= SEMANTIC_THRESHOLD:
            sim_val = sim_scores[best]
            evidence_hits += sim_val
            trace.append(f"triage: semantic confirms {best} (sim={sim_val:.2f})")
        trace.append(f"triage: chose {best}")

    urgent, urgency_negated = _detect_urgency(text, trace)
    if urgent:
        trace.append(f"triage: escalating urgent {best} inquiry")

    emotion, emotion_strength, emotion_hits = detect_emotion(text, is_negated, trace)

    customer_profile = None
    customer_id = state.get("customer_id") or ""
    if customer_id:
        cust_res = tools.lookup_customer(customer_id)
        if cust_res.get("status") == "ok":
            customer_profile = cust_res["result"]

    beliefs = build_beliefs(
        best_category=best,
        scores=scores,
        evidence_count=evidence_hits,
        emotion=emotion,
        emotion_strength=emotion_strength,
        emotion_hits=emotion_hits,
        urgent=urgent,
        urgency_negated=urgency_negated,
        negated_categories=negated_categories,
        customer_profile=customer_profile,
        trace=trace,
    )

    return {
        "category": best,
        "urgent": urgent,
        "emotion": emotion,
        "confidence": beliefs["topic"]["confidence"],
        "scores": scores,
        "beliefs": beliefs,
        "trace": trace,
    }
