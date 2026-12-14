from state import TriageState


def output_node(state: TriageState) -> dict:
    return {"trace": ["output: finished"]}