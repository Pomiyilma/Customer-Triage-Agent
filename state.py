import operator
from typing import Annotated, TypedDict


class TriageState(TypedDict):
    message: str
    category: str
    urgent: bool
    scores: dict
    status: str
    action: str
    response: str
    trace: Annotated[list, operator.add]
