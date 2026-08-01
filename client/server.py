from __future__ import annotations

import argparse
import builtins
import contextlib
import io
import json
import sys
import threading
import time
import uuid
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


CLIENT_DIR = Path(__file__).resolve().parent
PROJECT_ROOT = CLIENT_DIR.parent
STATIC_DIR = CLIENT_DIR / "static"

if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from main import run_turn  # noqa: E402


REQUEST_LOCK = threading.Lock()
CONVERSATIONS: dict[str, list[dict[str, Any]]] = {}


def compact_state(result: dict[str, Any]) -> dict[str, Any]:
    keys = [
        "final_response",
        "error",
        "intent",
        "confidence",
        "triage_summary",
        "requires_policy",
        "requires_financial_action",
        "retrieved_context",
        "retrieved_sources",
        "completed_agents",
        "agent_trace",
        "selected_tool",
        "tool_arguments",
        "tool_result",
        "critic_status",
        "critic_feedback",
        "reflection_count",
        "pending_refund_request",
        "verified_orders",
        "financial_complete",
        "identity_verified",
        "identity_message",
        "human_approved",
        "approval_message",
        "operator",
        "audit_id",
        "audit_timestamp",
    ]

    return {key: make_json_safe(result.get(key)) for key in keys if key in result}


def make_json_safe(value: Any) -> Any:
    if value is None or isinstance(value, str | int | float | bool):
        return value

    if isinstance(value, dict):
        return {str(key): make_json_safe(item) for key, item in value.items()}

    if isinstance(value, list | tuple | set):
        return [make_json_safe(item) for item in value]

    content = getattr(value, "content", None)
    if content is not None:
        return {
            "type": value.__class__.__name__,
            "content": make_json_safe(content),
        }

    return str(value)


@contextlib.contextmanager
def patched_approval_input(decision: str):
    original_input = builtins.input

    def fake_input(prompt: str = "") -> str:
        print(f"{prompt}{decision}")
        return decision

    builtins.input = fake_input
    try:
        yield
    finally:
        builtins.input = original_input


def execute_turn(payload: dict[str, Any]) -> dict[str, Any]:
    user_input = str(payload.get("message", "")).strip()
    if not user_input:
        raise ValueError("message is required")

    thread_id = str(payload.get("thread_id") or f"web-{uuid.uuid4().hex[:8]}")
    operator = str(payload.get("operator") or "web-operator").strip() or "web-operator"
    approve = bool(payload.get("auto_approve", False))
    approval_decision = "approve" if approve else "reject"

    started_at = time.time()
    output = io.StringIO()

    with REQUEST_LOCK:
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            with patched_approval_input(approval_decision):
                result = run_turn(
                    user_input=user_input,
                    thread_id=thread_id,
                    operator=operator,
                )

    elapsed_ms = round((time.time() - started_at) * 1000)
    state = compact_state(result)
    response = {
        "thread_id": thread_id,
        "operator": operator,
        "message": user_input,
        "elapsed_ms": elapsed_ms,
        "auto_approve": approve,
        "state": state,
        "console": output.getvalue(),
    }

    CONVERSATIONS.setdefault(thread_id, []).append(response)
    return response


class AgentClientHandler(BaseHTTPRequestHandler):
    server_version = "AgentClient/1.0"

    def do_GET(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path in {"/", "/index.html"}:
            self.serve_file(STATIC_DIR / "index.html", "text/html; charset=utf-8")
            return

        if parsed.path == "/static/styles.css":
            self.serve_file(STATIC_DIR / "styles.css", "text/css; charset=utf-8")
            return

        if parsed.path == "/static/app.js":
            self.serve_file(STATIC_DIR / "app.js", "application/javascript; charset=utf-8")
            return

        if parsed.path == "/api/health":
            self.send_json(
                {
                    "ok": True,
                    "service": "customer-support-mas-client",
                    "project_root": str(PROJECT_ROOT),
                }
            )
            return

        if parsed.path == "/api/history":
            self.send_json({"conversations": make_json_safe(CONVERSATIONS)})
            return

        self.send_error(HTTPStatus.NOT_FOUND)

    def do_POST(self) -> None:
        parsed = urlparse(self.path)

        if parsed.path != "/api/chat":
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        try:
            content_length = int(self.headers.get("Content-Length", "0"))
            raw_body = self.rfile.read(content_length)
            payload = json.loads(raw_body.decode("utf-8") or "{}")
            response = execute_turn(payload)
        except ValueError as error:
            self.send_json({"error": str(error)}, status=HTTPStatus.BAD_REQUEST)
            return
        except Exception as error:
            self.send_json({"error": str(error)}, status=HTTPStatus.INTERNAL_SERVER_ERROR)
            return

        self.send_json(response)

    def serve_file(self, path: Path, content_type: str) -> None:
        if not path.exists():
            self.send_error(HTTPStatus.NOT_FOUND)
            return

        data = path.read_bytes()
        self.send_response(HTTPStatus.OK)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def send_json(self, payload: dict[str, Any], status: HTTPStatus = HTTPStatus.OK) -> None:
        data = json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, format: str, *args: Any) -> None:
        print(f"[client] {self.address_string()} - {format % args}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Cliente web para customer-support-mas")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", default=8080, type=int)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), AgentClientHandler)
    print(f"Cliente web disponible en http://{args.host}:{args.port}")
    print("Presiona Ctrl+C para detenerlo.")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServidor detenido.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
