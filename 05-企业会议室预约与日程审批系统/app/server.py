"""通用 HTTP 服务：CRUD 由框架提供，自定义动作由 app/features/*.py 注册。"""
import importlib.util
import json
import os
import sys
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
WEB = os.path.join(BASE, "web")
FEATURES = os.path.join(BASE, "app", "features")
SPEC_PATH = os.path.join(BASE, "design_spec.json")

if BASE not in sys.path:
    sys.path.insert(0, BASE)

from app import db  # noqa: E402
from app.registry import Registry, Response  # noqa: E402

REGISTRY = None
LOADED = []


def load_spec():
    try:
        with open(SPEC_PATH, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"project": {"name": "通用项目"}, "features": [], "entities": []}


SPEC = load_spec()


def _meta(params, query, body):
    return {
        "ok": True,
        "project": SPEC.get("project", {}),
        "features": SPEC.get("features", []),
        "entities": SPEC.get("entities", []),
        "loaded_features": LOADED,
    }


def _required(feature):
    return [f["name"] for f in feature.get("fields", []) if f.get("required")]


def _feature(table, key):
    return next((f for f in SPEC.get("features", []) if f["key"] == key), {})


def _list_handler(table):
    def handler(params, query, body):
        filters = {k: v for k, v in query.items() if v not in ("", None)}
        return {"ok": True, "items": db.list_rows(table, filters)}
    return handler


def _create_handler(table, key):
    def handler(params, query, body):
        feature = _feature(table, key)
        for name in _required(feature):
            if body.get(name) in (None, ""):
                return Response(json.dumps({"ok": False, "error": "缺少必填字段：%s" % name},
                                           ensure_ascii=False), 400)
        row_id = db.insert_row(table, body)
        return Response(json.dumps({"ok": True, "id": row_id, "item": db.get_row(table, row_id)},
                                   ensure_ascii=False), 201)
    return handler


def _update_handler(table):
    def handler(params, query, body):
        ok = db.update_row(table, params.get("id"), body)
        return Response(json.dumps({"ok": bool(ok), "item": db.get_row(table, params.get("id"))},
                                   ensure_ascii=False), 200 if ok else 404)
    return handler


def _delete_handler(table):
    def handler(params, query, body):
        db.delete_row(table, params.get("id"))
        return {"ok": True}
    return handler


def _load_features(registry):
    """加载所有 feature 模块，返回 {模块名: module}；显式 register 优先。"""
    loaded = {}
    if not os.path.isdir(FEATURES):
        return loaded
    for name in sorted(os.listdir(FEATURES)):
        if not name.endswith(".py") or name.startswith("_"):
            continue
        path = os.path.join(FEATURES, name)
        spec = importlib.util.spec_from_file_location("app.features." + name[:-3], path)
        if spec is None or spec.loader is None:
            continue
        mod = importlib.util.module_from_spec(spec)
        try:
            spec.loader.exec_module(mod)
            loaded[name[:-3]] = mod
            if hasattr(mod, "register"):
                mod.register(registry)
        except Exception as exc:
            print("[feature] 加载失败 %s: %s" % (name, exc))
    return loaded


def _fallback_action_handler(modules, feature, action):
    """AI 写了 handler 却漏写 register 时，按动作名挂接真实 handler（绝不伪造返回值）。"""
    import inspect
    keys = [str(feature.get("key") or ""),
            str(action.get("key") or ""),
            str(action.get("label") or "")]
    candidates = []
    for mod_key, mod in modules.items():
        if not any(k and (k in mod_key or k in str(feature.get("label") or "")) for k in keys):
            continue
        for fn_name, fn in vars(mod).items():
            if fn_name.startswith("_") or not callable(fn):
                continue
            try:
                sig = inspect.signature(fn)
                params = [p for p in sig.parameters.values()
                          if p.kind in (inspect.Parameter.POSITIONAL_ONLY,
                                        inspect.Parameter.POSITIONAL_OR_KEYWORD)]
                if len(params) != 3 or any(p.default is not inspect.Parameter.empty for p in params):
                    continue
            except (TypeError, ValueError):
                continue
            blob = (mod_key + " " + fn_name + " " + str(action.get("label") or "")).lower()
            score = sum(1 for k in keys if k and k.lower() in blob)
            candidates.append((score, fn_name, fn))
    if not candidates:
        return None
    candidates.sort(key=lambda x: (-x[0], x[1]))
    return candidates[0][2]


def build_registry():
    registry = Registry()
    # 先加载 feature 自定义动作，再补通用 CRUD；自定义动作优先匹配
    global LOADED
    modules = _load_features(registry)
    LOADED = sorted(modules.keys())
    registry.add("GET", "/api/health", lambda *a: {"ok": True, "service": "generic-app"})
    registry.add("GET", "/api/meta", _meta)
    # 框架数据接口：/api/data/<key> 提供完整 CRUD（AI 前端契约），GET 始终返回全量记录，
    # 不会被 feature 自定义 GET 动作覆盖或加必填校验
    for f in SPEC.get("features", []):
        key, table = f["key"], f["entity"]
        # 功能键与实体名都提供 CRUD 别名：AI 业务模块按实体名写表时，
        # /api/data/<key> 与 /api/data/<entity> 都能查到同一份数据。
        for k in {key, table}:
            if not k:
                continue
            registry.add("GET", "/api/data/%s" % k, _list_handler(table))
            registry.add("POST", "/api/data/%s" % k, _create_handler(table, key))
            registry.add("PUT", "/api/data/%s/<id>" % k, _update_handler(table))
            registry.add("DELETE", "/api/data/%s/<id>" % k, _delete_handler(table))
    # 业务动作已声明的路径不得被通用 CRUD 抢占：否则 feature 注册失败时
    # /api/login 会被「新增用户」接管，返回 201 假成功而不是暴露未实现错误。
    action_paths = {(str(a.get("method") or "GET").upper(), a.get("path"))
                    for f in SPEC.get("features", []) for a in f.get("actions", [])
                    if a.get("path")}
    for f in SPEC.get("features", []):
        key, table = f["key"], f["entity"]
        for m, p, h in (("GET", "/api/%s" % key, _list_handler(table)),
                        ("POST", "/api/%s" % key, _create_handler(table, key)),
                        ("PUT", "/api/%s/<id>" % key, _update_handler(table)),
                        ("DELETE", "/api/%s/<id>" % key, _delete_handler(table))):
            if (m, p) not in action_paths:
                registry.add(m, p, h)
    # 先尝试挂接 AI 已写但漏注册的 handler，仍未实现的 action 才用 501 明确暴露
    for f in SPEC.get("features", []):
        for action in f.get("actions", []):
            path, method = action.get("path", ""), str(action.get("method") or "GET").upper()
            if path and not registry.has(method, path):
                handler = _fallback_action_handler(modules, f, action)
                if handler is not None:
                    registry.add(method, path, handler)
    for f in SPEC.get("features", []):
        for action in f.get("actions", []):
            path, method = action.get("path", ""), action.get("method", "GET")
            if path and not registry.has(method, path):
                def _missing(params, query, body, _a=action):
                    return Response(json.dumps(
                        {"ok": False, "error": "动作未实现：%s" % _a.get("label")},
                        ensure_ascii=False), 501)
                registry.add(method, path, _missing)
    return registry


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):
        pass

    def _send(self, response):
        body = response.body.encode("utf-8") if isinstance(response.body, str) else response.body
        self.send_response(response.status)
        self.send_header("Content-Type", response.content_type)
        self.send_header("Content-Length", str(len(body)))
        for k, v in response.headers.items():
            self.send_header(k, v)
        self.end_headers()
        try:
            self.wfile.write(body)
        except (BrokenPipeError, ConnectionResetError):
            pass

    def _serve(self, path, ctype):
        try:
            with open(path, "rb") as f:
                self._send(Response(f.read(), 200, ctype))
        except FileNotFoundError:
            self._send(Response("not found", 404, "text/plain; charset=utf-8"))

    def _handle(self):
        parsed = urlparse(self.path)
        path = parsed.path
        if path in ("/", "/index.html"):
            return self._serve(os.path.join(WEB, "index.html"), "text/html; charset=utf-8")
        if path in ("/app.js", "/style.css"):
            ctype = "application/javascript; charset=utf-8" if path.endswith(".js") else "text/css; charset=utf-8"
            return self._serve(os.path.join(WEB, path.lstrip("/")), ctype)
        body = {}
        if self.command in ("POST", "PUT", "PATCH", "DELETE"):
            try:
                length = int(self.headers.get("Content-Length") or 0)
                raw = self.rfile.read(length).decode("utf-8") if length else "{}"
                body = json.loads(raw or "{}")
            except Exception:
                body = {}
        global REGISTRY
        if REGISTRY is None:
            REGISTRY = build_registry()
        query = {k: v[-1] for k, v in parse_qs(parsed.query).items()}
        self._send(REGISTRY.dispatch(self.command, path, query, body))

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def do_PUT(self):
        self._handle()

    def do_DELETE(self):
        self._handle()


def create_server(port=8080, host="127.0.0.1"):
    global REGISTRY
    db.init_db()
    REGISTRY = build_registry()
    return ThreadingHTTPServer((host, port), Handler)


def main():
    port = 8080
    if len(sys.argv) > 1:
        try:
            port = int(sys.argv[1])
        except ValueError:
            pass
    server = create_server(port)
    print("=" * 56)
    print("  通用应用已启动：http://127.0.0.1:%d/" % port)
    print("  功能：%s" % ", ".join(f.get("label", f.get("key")) for f in SPEC.get("features", [])))
    print("=" * 56)
    # 被编排器作为预览子进程拉起时（APP_NO_BROWSER=1）不再额外弹系统浏览器
    if not os.environ.get("APP_NO_BROWSER"):
        try:
            webbrowser.open("http://127.0.0.1:%d/" % port)
        except Exception:
            pass
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("已退出")


if __name__ == "__main__":
    main()
