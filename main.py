from graph import build_graph

EXAMPLES = [
    # Slide 22 core inquiries
    "I was charged twice this month",
    "The app crashes when I open it",
    "What are your opening hours?",
    "This is unacceptable, worst service ever",
    "My refund failed with an error",
    "I can’t log in to pay my invoice",
    # Milestone 4 & Priority 1 extensions
    "Where is my package? Tracking ORD-100 shows it was shipped",
    "Urgent: my payment failed and I need access now",
    "This is not urgent, what are your opening hours?",
    "I could not log in to view my account",
    # Priority 2 extensions: unseen phrasing via TF-IDF + separate emotion/beliefs
    "I got double debited on my bank statement",
    "I am furious that my package ORD-200 is delayed",
]


def run_with_stream(app, message: str, print_steps: bool = True) -> tuple[dict, list[str]]:
    """Execute the graph using app.stream(), printing each node step as it runs."""
    state: dict = {"message": message, "trace": []}
    path: list[str] = []

    for step in app.stream({"message": message, "trace": []}, stream_mode="updates"):
        for node_name, updates in step.items():
            path.append(node_name)
            if print_steps:
                summary = updates.get("action") or updates.get("category") or "ok"
                print(f"  [stream] {node_name} -> {summary}")
            for key, value in updates.items():
                if key == "trace":
                    state["trace"] = state.get("trace", []) + value
                else:
                    state[key] = value

    return state, path


def show(app, message: str) -> None:
    print(f"\nCustomer: {message}")
    result, path = run_with_stream(app, message, print_steps=True)
    print(f"Path:     {' -> '.join(path)}")
    print(
        f"Category: {result['category']} "
        f"(urgent={result.get('urgent', False)}, "
        f"emotion={result.get('emotion', 'calm')}, "
        f"confidence={result.get('confidence', 0.0)}, "
        f"status={result.get('status')})"
    )
    print(f"Action:   {result['action']}")
    print(f"Reply:    {result['response']}")
    print("Why:")
    for line in result["trace"]:
        print(f"  - {line}")


if __name__ == "__main__":
    app = build_graph()
    for example in EXAMPLES:
        show(app, example)

    print("\nType your own message, or press Enter to quit.")
    while True:
        try:
            message = input("> ").strip()
        except EOFError:
            break
        if not message:
            break
        show(app, message)
