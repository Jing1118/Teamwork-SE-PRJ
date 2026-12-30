"""验收测试（对齐 DesignSpec 验收标准逐条核对，见第 8 讲「验收测试」）。"""
import json
import os

from tests._helpers import AppTest, call

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(_BASE, "design_spec.json"), encoding="utf-8") as _f:
    _SPEC = json.load(_f)


class TestAcceptanceSpec(AppTest):
    def test_acceptance_criteria_traceable(self):
        features = _SPEC.get("features") or []
        self.assertTrue(features, "DesignSpec 未声明任何功能点")
        for feat in features:
            acs = feat.get("acceptance") or []
            self.assertTrue(acs, "功能 %s 缺少验收标准" % feat.get("key"))
            for ac in acs:
                self.assertIsInstance(ac, str) and self.assertGreaterEqual(len(ac.strip()), 4)
            rules = feat.get("business_rules") or []
            self.assertTrue(rules, "功能 %s 缺少业务规则" % feat.get("key"))

    def test_feature_crud_and_actions_reachable(self):
        for feat in _SPEC.get("features", []):
            key = feat.get("key")
            if key:
                status, data = call("GET", "/api/data/%s" % key)
                self.assertEqual(status, 200, "功能 %s 列表接口应可用" % key)
                self.assertTrue(data.get("ok") and isinstance(data.get("items"), list))
            for act in feat.get("actions") or []:
                method = str(act.get("method") or "GET").upper()
                path = act.get("path") or ""
                if not path.startswith("/api/"):
                    continue
                # 路径占位符必须替换为真实示例值，不能把字面量 <activity_id> 发给后端
                import re as _re
                path = _re.sub(r"<[A-Za-z_][\w]*>", "1", path)
                status, data = call(method, path,
                                    query={} if method == "GET" else None,
                                    body=None if method == "GET" else {})
                self.assertLess(status, 500, "%s %s 验收调用崩溃：%s" % (method, path, data))
                self.assertNotIn(status, (404, 501), "%s %s 业务动作未实现" % (method, path))
