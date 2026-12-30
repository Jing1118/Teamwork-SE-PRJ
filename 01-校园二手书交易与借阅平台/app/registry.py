"""极简路由注册表。"""
import json
import re
from urllib.parse import unquote


class Response:
    def __init__(self, body="", status=200,
                 content_type="application/json; charset=utf-8", headers=None):
        self.body = body
        self.status = status
        self.content_type = content_type
        self.headers = headers or {}


class Registry:
    def __init__(self):
        self.routes = []

    def add(self, method, pattern, handler):
        regex = "^" + re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", pattern) + "$"
        self.routes.append((method.upper(), re.compile(regex), handler))

    def has(self, method, pattern):
        regex = "^" + re.sub(r"<(\w+)>", r"(?P<\1>[^/]+)", pattern) + "$"
        return any(m == method.upper() and rx.pattern == regex for m, rx, _ in self.routes)

    def dispatch(self, method, path, query, body):
        for m, regex, handler in self.routes:
            if m != method.upper():
                continue
            match = regex.match(path)
            if not match:
                continue
            try:
                params = {k: unquote(v) if isinstance(v, str) else v for k, v in match.groupdict().items()}
                result = handler(params, query, body)
            except Exception as exc:
                return Response(json.dumps(
                    {"ok": False, "error": "%s: %s" % (type(exc).__name__, exc)},
                    ensure_ascii=False), 500)
            if isinstance(result, Response):
                return result
            if isinstance(result, tuple):
                return Response(json.dumps(result[1], ensure_ascii=False, default=str), result[0])
            return Response(json.dumps(result, ensure_ascii=False, default=str), 200)
        return Response(json.dumps({"ok": False, "error": "not found: " + path},
                                   ensure_ascii=False), 404)
