import json
import threading
import urllib.request

from tests._helpers import AppTest
from app.server import create_server


class TestIntegration(AppTest):
    def test_http_flow(self):
        server = create_server(0)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        base = "http://127.0.0.1:%d" % server.server_address[1]
        try:
            with urllib.request.urlopen(base + "/api/meta", timeout=5) as r:
                meta = json.loads(r.read().decode("utf-8"))
            self.assertTrue(meta.get("ok"))
            with urllib.request.urlopen(base + "/", timeout=5) as r:
                self.assertIn("<html", r.read().decode("utf-8").lower())
        finally:
            server.shutdown()
            server.server_close()
