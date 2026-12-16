from state import TriageState

def output_node(state: TriageState) -> dict:  #checkout desk (single exit)
    return {"trace": ["output: finished"]}