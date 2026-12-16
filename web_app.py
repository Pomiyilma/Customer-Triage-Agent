import argparse
import json
import threading
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import tools
from graph import build_graph

UI_DIR = Path(__file__).parent / "ui"

PRESETS = [
    {
        "label": "Duplicate Charge (INV-100)",
        "tag": "3-Tool Billing",
        "message": "I was charged twice on invoice INV-100",
        "customer_id": "",
    },
    {
        "label": "Delayed Order (ORD-200 + Furious)",
        "tag": "Emotion + Shipping",
        "message": "I am furious that my package ORD-200 is delayed",
        "customer_id": "",
    },
    {
        "label": "Unseen Phrasing (TF-IDF)",
        "tag": "Semantic Match",
        "message": "I got double debited on my bank statement",
        "customer_id": "",
    },
    {
        "label": "Urgent Escalation",
        "tag": "Urgent Path",
        "message": "Urgent: my payment failed and I need access now",
        "customer_id": "",
    },
    {
        "label": "Not Urgent (Negation)",
        "tag": "Negation Check",
        "message": "This is not urgent, what are your opening hours?",
        "customer_id": "",
    },
    {
        "label": "Mixed Intent (Login vs Invoice)",
        "tag": "Rule Priority",
        "message": "I can’t log in to pay my invoice",
        "customer_id": "",
    },
    {
        "label": "VIP Customer Prior",
        "tag": "Belief Prior",
        "message": "My refund failed with an error",
        "customer_id": "CUST-1",
    },
    {
        "label": "Empty Input Failure",
        "tag": "Error Path",
        "message": "   ",
        "customer_id": "",
    },
]

GRAPH_APP = build_graph()


def execute_triage_stream(message: str, customer_id: str = "") -> dict:
    """Run the compiled LangGraph via app.stream() and capture every node step."""
    state: dict = {
        "message": message,
        "customer_id": customer_id,
        "trace": [],
    }
    path: list[str] = []
    steps: list[dict] = []

    initial = {"message": message, "customer_id": customer_id, "trace": []}
    for chunk in GRAPH_APP.stream(initial, stream_mode="updates"):
        for node_name, updates in chunk.items():
            path.append(node_name)
            steps.append({"node": node_name, "updates": updates})
            for key, value in updates.items():
                if key == "trace":
                    state["trace"] = state.get("trace", []) + value
                else:
                    state[key] = value

    return {
        "path": path,
        "steps": steps,
        "state": state,
        "tickets": list(tools.TICKETS),
    }


class TriageHandler(BaseHTTPRequestHandler):
    """Serve the interactive UI and JSON API endpoints."""

    def _send_json(self, payload: dict, status: int = HTTPStatus.OK) -> None:
        body = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def _send_html(self, html_path: Path) -> None:
        if not html_path.exists():
            self._send_json({"error": "UI file not found"}, HTTPStatus.NOT_FOUND)
            return
        body = html_path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        if self.path in {"/", "/index.html"}:
            self._send_html(UI_DIR / "index.html")
        elif self.path == "/api/presets":
            self._send_json({"presets": PRESETS, "tickets": list(tools.TICKETS)})
        else:
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(length) if length > 0 else b"{}"
        try:
            data = json.loads(raw_body.decode("utf-8"))
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON"}, HTTPStatus.BAD_REQUEST)
            return

        if self.path == "/api/triage":
            message = data.get("message", "")
            customer_id = data.get("customer_id", "")
            result = execute_triage_stream(message, customer_id)
            self._send_json(result)
        elif self.path == "/api/reset":
            tools.TICKETS.clear()
            tools._TICKET_COUNTERS.clear()
            self._send_json({"ok": True, "tickets": []})
        else:
            self._send_json({"error": "Not found"}, HTTPStatus.NOT_FOUND)

    def log_message(self, format: str, *args) -> None:
        # Keep terminal output clean during live demos.
        return


def serve(host: str = "127.0.0.1", port: int = 8000, open_browser: bool = True) -> None:
    server = ThreadingHTTPServer((host, port), TriageHandler)
    url = f"http://{host}:{port}"
    print(f"Triage Studio running at {url} (Press Ctrl+C to stop)")
    if open_browser:
        threading.Timer(0.6, lambda: webbrowser.open(url)).start()
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down Triage Studio.")
    finally:
        server.server_close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Run the interactive LangGraph Triage UI.")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--no-browser", action="store_true")
    args = parser.parse_args()
    serve(port=args.port, open_browser=not args.no_browser)
