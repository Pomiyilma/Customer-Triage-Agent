import operator
from typing import Annotated, TypedDict

 #state (Short term memory) , everything known about 1 customer 

class TriageState(TypedDict):    
    message: str
    category: str
    urgent: bool
    scores: dict
    status: str
    action: str
    response: str
    trace: Annotated[list, operator.add]     #each node says "i did this" ==== old_trace + new_trace
