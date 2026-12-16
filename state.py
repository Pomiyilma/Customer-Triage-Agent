import operator
from typing import Annotated, TypedDict

# state (Short term memory) , everything known about 1 customer


class TriageState(TypedDict):
    message: str
    customer_id: str
    category: str
    urgent: bool
    emotion: str
    confidence: float
    scores: dict
    beliefs: dict
    status: str
    action: str
    response: str
    trace: Annotated[list, operator.add]
