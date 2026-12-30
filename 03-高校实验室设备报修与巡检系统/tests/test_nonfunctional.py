"""非功能测试（对齐第 8 讲：性能 / 安全 / 可用性 / 兼容性）。"""
import json
import os
import time

from tests._helpers import AppTest, call

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(_BASE, "design_spec.json"), encoding="utf-8") as _f:
    _SPEC = json.load(_f)


class TestNonFunctional(AppTest):
    def test_performance_p95_under_2s(self):
        key = next((f.get("key") for f in _SPEC.get("features", []) if f.get("key")), None)
        if not key:
            self.skipTest("无功能键可测")
        elapsed = []
        for _ in range(10):
            t0 = time.perf_counter()
            status, data = call("GET", "/api/data/%s" % key)
            elapsed.append(time.perf_counter() - t0)
            self.assertEqual(status, 200)
        elapsed.sort()
        p95 = elapsed[int(0.95 * (len(elapsed) - 1))]
        self.assertLess(p95, 2.0, "P95 响应 %.3fs 超过 2s 阈值" % p95)

    def test_security_no_plaintext_password_or_traceback_leak(self):
        feat_dir = os.path.join(_BASE, "app", "features")
        for fn in os.listdir(feat_dir) if os.path.isdir(feat_dir) else []:
            if not fn.endswith(".py"):
                continue
            with open(os.path.join(feat_dir, fn), encoding="utf-8") as f:
                code = f.read()
            if "password" in code.lower() and fn.lower().startswith(("login", "auth", "user_")):
                self.assertTrue(("sha256" in code.lower() or "pbkdf2" in code.lower()),
                                "%s 涉及密码却未见哈希处理" % fn)
        key = next((f.get("key") for f in _SPEC.get("features", []) if f.get("key")), None)
        if key:
            status, data = call("POST", "/api/data/%s" % key, {})
            if status >= 400:
                self.assertNotIn("Traceback", str(data), "错误响应不得泄漏堆栈")

    def test_compatibility_offline_assets(self):
        with open(os.path.join(_BASE, "web", "index.html"), encoding="utf-8") as f:
            html = f.read()
        with open(os.path.join(_BASE, "web", "style.css"), encoding="utf-8") as f:
            css = f.read()
        with open(os.path.join(_BASE, "web", "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertNotIn("https://cdn", html + css + js, "不得依赖外部 CDN")
        self.assertIn("/style.css", html)
        self.assertIn("/app.js", html)
