import re

from rules import NEGATORS, PRIORITY, RULES, URGENT_PHRASES
from state import TriageState


def normalize(text: str) -> str:  #lowercase text, expand contractions, and keep alphabetic words
    text = text.lower().replace("’", "'")
    text = text.replace("can't", "cannot").replace("n't", " not")
    return " ".join(re.findall(r"[a-z]+", text))


def is_negated(text: str, start: int) -> bool:  #return True if a negator appears in the two words immediately before start
    previous_two = text[:start].split()[-2:]
    return any(word in NEGATORS for word in previous_two)



 #!!!! 
def _overlaps(span: tuple[int, int], used_spans: list[tuple[int, int]]) -> bool:
    start, end = span
    return any(start < u_end and end > u_start for u_start, u_end in used_spans)


def _detect_urgency(text: str, trace: list[str]) -> bool:
    for phrase in sorted(URGENT_PHRASES, key=len, reverse=True):  #larger phrase describes the situation better
        match = re.search(rf"\b{re.escape(phrase)}\b", text)
        if not match:
            continue
        if is_negated(text, match.start()):
            trace.append(f"triage: ignored '{phrase}' (negated)")
            continue
        trace.append(f"triage: detected urgency ('{phrase}')")
        return True
    return False


#REASONING AND THOUGHT
def triage_node(state: TriageState) -> dict: #score categories with longest-match span rules and detect urgency
    text = normalize(state["message"])  #haven't examined message yet
    scores = {name: 0 for name in PRIORITY}
    trace = []
    used_spans: list[tuple[int, int]] = []

    ordered_rules = sorted(
        (
            (category, phrase, points)   #bc rules is dictionary of dictionary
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
                break
            scores[category] += points
            used_spans.append(match.span())
            trace.append(f"triage: '{phrase}' gives {category} +{points}")
            break

    # max() keeps the first of equal scores, so PRIORITY breaks ties.
    best = max(PRIORITY, key=lambda name: scores[name])
    if scores[best] == 0:
        best = "general"
        trace.append("triage: nothing matched, sending to general")
    else:
        trace.append(f"triage: chose {best}")

    urgent = _detect_urgency(text, trace)
    if urgent:
        trace.append(f"triage: escalating urgent {best} inquiry")

    return {"category": best, "urgent": urgent, "scores": scores, "trace": trace}
