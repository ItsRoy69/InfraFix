import importlib.util
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

def test_rest_client():
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            if self.headers.get("Authorization") != "Bearer demo":
                self.send_response(401); self.end_headers(); return
            if self.path == "/items":
                body = {"items": [1, 2], "next": "page-2"}
            else:
                body = {"items": [3], "next": None}
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps(body).encode())
        def log_message(self, *args):
            pass
    server = HTTPServer(("127.0.0.1", 0), Handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    spec = importlib.util.spec_from_file_location("client", "/app/client.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    actual = module.fetch_items(f"http://127.0.0.1:{server.server_port}")
    server.shutdown()
    assert actual == [1, 2, 3]
