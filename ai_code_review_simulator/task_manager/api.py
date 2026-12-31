"""JSON HTTP API for tasks (standard library only).

Run: python3 -m task_manager.api   (serves on http://127.0.0.1:8000)
"""
import json
from datetime import date
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

from .tasks import TaskFilter, TaskStore


def make_handler(store: TaskStore, clock=date.today):
    """clock returns "today"; tests inject a fixed date."""

    class TaskHandler(BaseHTTPRequestHandler):
        def do_GET(self):
            url = urlsplit(self.path)
            if url.path == "/tasks":
                self._send(200, [task.to_dict() for task in store.list_all()])
            elif url.path == "/tasks/filter":
                self._filter(url.query)
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            if urlsplit(self.path).path != "/tasks":
                self._send(404, {"error": "not found"})
                return
            length = int(self.headers.get("Content-Length", 0))
            try:
                body = json.loads(self.rfile.read(length) or b"{}")
                if not isinstance(body, dict):
                    raise ValueError("request body must be a JSON object")
                task = store.add(body.get("title"), body.get("status", "todo"), body.get("due_date"))
            except ValueError as exc:  # includes json.JSONDecodeError
                self._send(400, {"error": str(exc)})
                return
            self._send(201, task.to_dict())

        def _filter(self, query: str) -> None:
            try:
                criteria = TaskFilter.from_query(parse_qs(query, keep_blank_values=True))
            except ValueError as exc:
                self._send(400, {"error": str(exc)})
                return
            tasks = store.filter(criteria, today=clock())
            self._send(200, [task.to_dict() for task in tasks])

        def _send(self, status: int, payload) -> None:
            data = json.dumps(payload).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def log_message(self, format, *args):  # keep test output quiet
            pass

    return TaskHandler


def run(host: str = "127.0.0.1", port: int = 8000) -> None:
    server = ThreadingHTTPServer((host, port), make_handler(TaskStore()))
    print(f"Serving on http://{host}:{port}")
    server.serve_forever()


if __name__ == "__main__":
    run()
