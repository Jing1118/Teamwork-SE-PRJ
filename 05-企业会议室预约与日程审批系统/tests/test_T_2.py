"""会议室空间资源 验收测试（由 SRS actions / 验收标准生成）。

打真实业务路由，验证动作已实现且必填校验生效，而非框架通用 CRUD。
"""
import json
import os

from tests._helpers import AppTest, call

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(_BASE, "design_spec.json"), encoding="utf-8") as _f:
    _SPEC = json.load(_f)
_KEY = "meeting_room"
_FEATURE = next((f for f in _SPEC.get("features", []) if f.get("key") == _KEY), {})


class TestAcceptance(AppTest):
    """每个 SRS action 必须真实实现（不得返回 501 动作未实现 / 404）。"""

    def _sample_body(self):
        out = {}
        for fld in _FEATURE.get("fields", []):
            name = fld.get("name")
            if not name:
                continue
            t = str(fld.get("type") or "text").lower()
            if name == "password" or t == "password":
                out[name] = "Admin1234"
            elif name == "captcha":
                out[name] = "8888"
            elif t == "number":
                out[name] = 1
            elif t == "checkbox":
                out[name] = True
            elif t in ("date", "datetime", "time"):
                out[name] = "2026-12-25 10:00:00"
            elif t == "select" and fld.get("options"):
                out[name] = fld["options"][0]
            else:
                out[name] = "test"
        return out

    def test_business_actions_implemented(self):
        import re as _re
        actions = _FEATURE.get("actions") or []
        self.assertTrue(actions, "SRS 未声明任何业务动作")
        for act in actions:
            method = str(act.get("method") or "GET").upper()
            path = _re.sub(r"<[A-Za-z_][\w]*>", "1", act.get("path") or "")
            self.assertTrue(path.startswith("/api/"), "非法动作路径: %s" % path)
            if method == "GET":
                query = {}
                for fld in _FEATURE.get("fields", []):
                    nm = fld.get("name")
                    if nm:
                        query[nm] = "1" if fld.get("type") == "number" else "test"
                status, data = call(method, path, query=query)
            else:
                status, data = call(method, path, self._sample_body())
            self.assertNotIn(status, (404, 501),
                             "%s %s 未实现或状态异常(status=%s): %s" % (method, path, status, data))

    def test_required_fields_rejected_when_missing(self):
        required = [f.get("name") for f in _FEATURE.get("fields", []) if f.get("required")]
        if not required:
            self.skipTest("本功能无必填字段")
        for act in _FEATURE.get("actions") or []:
            method = str(act.get("method") or "GET").upper()
            path = act.get("path") or ""
            # 读接口(GET)按查询条件过滤，不强制要求实体的全部必填字段；
            # 必填校验只针对写操作(POST/PUT/DELETE)，避免把合法的无参查询误判为缺陷。
            if method == "GET":
                continue
            # 路径参数在 URL 中提供、登出类动作无需请求体，不按「缺请求体必 4xx」断言
            import re as _re
            path_keys = set(_re.findall(r"<([A-Za-z_][\w]*)>", path))
            body_required = [n for n in required if n not in path_keys]
            if not body_required or "<" in path or "logout" in str(act.get("key", "")).lower() \
                    or "logout" in path.lower() \
                    or any(k in path.lower() for k in ("/search", "/query", "/mine", "/summary", "/detail", "/list", "/available")):
                continue
            status, data = call(method, path, {})
            self.assertGreaterEqual(
                status, 400,
                "%s %s 缺少必填字段不应成功(status=%s): %s" % (method, path, status, data))

