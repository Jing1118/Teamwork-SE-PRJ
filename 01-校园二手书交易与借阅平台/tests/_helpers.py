import json
import os
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

from app import db  # noqa: E402
from app.registry import Response  # noqa: E402
from app.server import build_registry  # noqa: E402

_REG = None


def registry():
    global _REG
    if _REG is None:
        _REG = build_registry()
    return _REG


def call(method, path, body=None, query=None):
    res = registry().dispatch(method, path, query or {}, body or {})
    if isinstance(res, Response):
        if isinstance(res.body, (dict, list)):
            return res.status, res.body
        raw = res.body.decode("utf-8") if isinstance(res.body, bytes) else res.body
        if "application/json" in res.content_type:
            return res.status, json.loads(raw)
        return res.status, raw
    return 200, res


class AppTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        db.init(os.path.join(self.tmp.name, "test.db"))
        db.init_db()

    def tearDown(self):
        self.tmp.cleanup()
