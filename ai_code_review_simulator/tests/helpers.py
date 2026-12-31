"""Shared test helper: run the API on a free port in a background thread."""
import json
import threading
import urllib.error
import urllib.request
from http.server import ThreadingHTTPServer

from task_manager.api import make_handler


class ApiServer:
    def __init__(self, store, **handler_kwargs):
        self.server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(store, **handler_kwargs))
        self.base = f"http://127.0.0.1:{self.server.server_address[1]}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def request(self, method, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = urllib.request.Request(self.base + path, data=data, method=method)
        try:
            with urllib.request.urlopen(req) as resp:
                return resp.status, json.loads(resp.read())
        except urllib.error.HTTPError as err:
            with err:
                return err.code, json.loads(err.read())

    def close(self):
        self.server.shutdown()
        self.server.server_close()
