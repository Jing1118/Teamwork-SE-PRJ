"""负向 / 异常测试（对齐第 8 讲测试计划）：空 payload、缺必填字段、非法 id、不存在记录。"""
import json
import os

from tests._helpers import AppTest, call

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(_BASE, "design_spec.json"), encoding="utf-8") as _f:
    _SPEC = json.load(_f)


class TestNegative(AppTest):
    def test_empty_payload_no_5xx(self):
        for feat in _SPEC.get("features", []):
            required = [f.get("name") for f in feat.get("fields", []) if f.get("required")]
            for act in feat.get("actions") or []:
                method = str(act.get("method") or "GET").upper()
                path = act.get("path") or ""
                if method == "GET":
                    continue
                import re as _re
                path = _re.sub(r"<[A-Za-z_][\w]*>", "1", path)
                status, data = call(method, path, {})
                self.assertLess(status, 500, "%s %s 空 payload 崩溃：%s" % (method, path, data))
                path_keys = set(_re.findall(r"<([A-Za-z_][\w]*)>", act.get("path") or ""))
                body_required = [n for n in required if n not in path_keys]
                if body_required and "<" not in (act.get("path") or "") and "logout" not in str(act.get("key", "")).lower() \
                        and "logout" not in path.lower():
                    self.assertGreaterEqual(status, 400,
                                            "%s %s 缺少必填字段应返回 4xx：%s" % (method, path, data))

    def test_invalid_id_no_5xx(self):
        for feat in _SPEC.get("features", []):
            key = feat.get("key")
            if not key:
                continue
            for method in ("GET", "PUT", "DELETE"):
                status, data = call(method, "/api/data/%s/99999999" % key,
                                    {} if method == "GET" else {"_probe": 1})
                self.assertLess(status, 500,
                                "%s /api/data/%s/99999999 非法 id 崩溃：%s" % (method, key, data))
                self.assertNotIn(status, (501,), "非法 id 不应返回未实现")

    def test_nonexistent_query_no_crash(self):
        for feat in _SPEC.get("features", []):
            key = feat.get("key")
            if not key:
                continue
            status, data = call("GET", "/api/data/%s" % key,
                                query={"q": "__no_such_record_999999__"})
            self.assertEqual(status, 200, "查询不存在记录应正常返回 200：%s" % (data,))
            self.assertTrue(isinstance(data, dict) and data.get("ok"), "返回契约应为 ok=True")
            self.assertIsInstance(data.get("items"), list, "返回契约应包含 items 列表")
