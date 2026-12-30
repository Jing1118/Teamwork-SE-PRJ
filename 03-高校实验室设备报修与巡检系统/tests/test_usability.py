"""生成应用可用性与前端资产验收（由 DesignSpec 自动生成）。"""
import hashlib
import json
import os

from tests._helpers import AppTest, call, db

_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(os.path.join(_BASE, "design_spec.json"), encoding="utf-8") as _f:
    _SPEC = json.load(_f)


class TestUsability(AppTest):
    def test_frontend_assets_ai_or_baseline(self):
        with open(os.path.join(_BASE, "web", "index.html"), encoding="utf-8") as f:
            html = f.read()
        with open(os.path.join(_BASE, "web", "style.css"), encoding="utf-8") as f:
            css = f.read()
        with open(os.path.join(_BASE, "web", "app.js"), encoding="utf-8") as f:
            js = f.read()
        self.assertIn('id="app-spec"', html)
        self.assertIn("/style.css", html)
        self.assertIn("/app.js", html)
        self.assertGreater(len(css), 150)
        self.assertGreater(len(js), 400)
        self.assertNotIn("https://cdn", html + css + js)

    def test_frontend_login_state_and_routing(self):
        """按前端实际来源验收：AI 前端走严格 DOM 契约，确定性基线走基线架构契约。"""
        import re
        with open(os.path.join(_BASE, "web", "index.html"), encoding="utf-8") as f:
            html = f.read()
        with open(os.path.join(_BASE, "web", "app.js"), encoding="utf-8") as f:
            js = f.read()
        with open(os.path.join(_BASE, "web", "style.css"), encoding="utf-8") as f:
            css = f.read()
        meta = {}
        try:
            with open(os.path.join(_BASE, "web", "design_meta.json"), encoding="utf-8") as f:
                meta = json.load(f) or {}
        except Exception:
            meta = {}
        ai_generated = bool(meta.get("ai_generated"))
        self.assertNotRegex(html, r"href\s*=\s*['\"]#['\"]",
                            "HTML 存在 href=\"#\" 空锚点，点击会触发 hashchange 后显示「页面不存在」")
        self.assertNotIn("页面不存在", js, "禁止渲染「页面不存在」兜底页")
        if not ai_generated:
            # 确定性基线架构：#app 由 app.js 整体渲染，导航/功能页由 FEATURES 动态生成，
            # 不使用 hash 路由；因此验收其真实可用的交互闭环，而不是 AI 专用 DOM 契约。
            self.assertIn('id="app"', html, "基线前端缺少 #app 挂载点")
            self.assertIn("FEATURES", js, "基线前端必须由规格动态生成导航与功能页")
            self.assertIn("fetch(", js, "基线前端必须真实调用后端接口")
            for verb in ("POST", "PUT", "DELETE"):
                self.assertIn(verb, js, "基线前端缺少 %s 请求（CRUD 不完整）" % verb)
            self.assertIn("<svg", js, "基线前端缺少 SVG 可视化图表")
            self.assertNotRegex(css, r"#logout-btn\s*\{[^}]*display\s*:\s*none",
                                "CSS 不得把 #logout-btn 基础样式写死 display:none")
            return
        # 以下仅对 AI 亲笔生成的前端生效（design_meta.json 的 ai_generated=true）
        app_tag = re.search(r"<script([^>]*)src=['\"]/?app\.js['\"]([^>]*)>\s*</script>", html, re.I)
        self.assertTrue(app_tag, "index.html 必须引入 /app.js")
        head = re.search(r"<head[^>]*>([\s\S]*?)</head>", html, re.I)
        app_m = re.search(r"id=['\"]app['\"]", html, re.I)
        defer = bool(re.search(r"\bdefer\b|\basync\b",
                               (app_tag.group(1) or "") + (app_tag.group(2) or ""), re.I))
        self.assertTrue(defer or (head is None or not (head.start() <= app_tag.start() <= head.end()))
                        and (app_m is None or app_tag.start() > app_m.start()),
                        "/app.js 必须在 #app 解析后执行（放到 </body> 前或加 defer），"
                        "否则 init() 中 getElementById('nav') 为 null 导致整页崩溃")
        self.assertNotIn('id="content-area"', html)
        self.assertNotIn('id="page-title"', html)
        nav = re.search(r"<nav[^>]*id=['\"]nav['\"][^>]*>([\s\S]*?)</nav>", html, re.I)
        self.assertTrue(nav and not re.search(r"<a\b", nav.group(1), re.I),
                        "#nav 必须为空容器，导航链接应由 app.js 按 S.features 动态渲染")
        for token in ('id="user-status"', 'id="logout-btn"'):
            self.assertIn(token, html, "缺少登录态元素 %s" % token)
        self.assertIn("function updateAuthState(", js,
                      "app.js 缺少 updateAuthState()，登录后侧栏会一直显示「未登录」")
        self.assertGreaterEqual(js.count("updateAuthState("), 2,
                                "app.js 必须在登录成功/退出时实际调用 updateAuthState()")
        self.assertIn("sessionStorage", js, "登录态必须持久化")
        self.assertTrue(
            "logoutBtn.hidden" in js or
            ("logout-btn" in js and ".hidden" in js and "getElementById" in js),
            "必须同步切换退出按钮的 hidden 属性")
        self.assertTrue(
            "logoutBtn.style.display" in js or
            ("logout-btn" in js and ".style.display" in js and "getElementById" in js),
            "必须同步切换 #logout-btn 的 style.display（'block'/'none'），避免 CSS 隐藏导致按钮不可见")
        self.assertIn("[hidden]", css, "CSS 必须定义 [hidden]{display:none!important} 让初始 hidden 生效")
        self.assertNotRegex(css, r"#logout-btn\s*\{[^}]*display\s*:\s*none",
                            "CSS 不得把 #logout-btn 基础样式写死 display:none，否则登录后退出按钮不可见")
        if any("login" in str(f.get("key", "")).lower() or "登录" in str(f.get("label", ""))
               for f in _SPEC.get("features", [])):
            self.assertIn("login-form", js, "存在登录功能时必须渲染 #login-form 登录表单")

    def test_custom_actions_no_server_error(self):
        for feat in _SPEC.get("features", []):
            for act in feat.get("actions") or []:
                method = str(act.get("method") or "GET").upper()
                path = act.get("path") or ""
                if not path.startswith("/api/"):
                    continue
                # 路径占位符必须替换为真实示例值，不能把字面量 <activity_id> 发给后端
                import re as _re
                path = _re.sub(r"<[A-Za-z_][\w]*>", "1", path)
                body = {}
                for fld in feat.get("fields", []):
                    nm = fld.get("name")
                    if not nm:
                        continue
                    if nm == "password":
                        body[nm] = "Admin1234"
                    elif nm == "captcha":
                        body[nm] = "8888"
                    elif fld.get("type") == "number":
                        body[nm] = 1
                    elif fld.get("type") in ("date", "datetime", "time"):
                        body[nm] = "2026-12-25 10:00:00"
                    elif fld.get("type") == "email":
                        body[nm] = "demo@example.com"
                    else:
                        body[nm] = "test"
                if method == "GET":
                    status, data = call(method, path, query=body)
                else:
                    status, data = call(method, path, body)
                self.assertLess(status, 500,
                                "%s %s 运行时崩溃：%s" % (method, path, data))

    def test_login_action_actually_works(self):
        for feat in _SPEC.get("features", []):
            text = ("%s %s %s" % (feat.get("key") or "", feat.get("label") or "",
                                  feat.get("desc") or "")).lower()
            if not ("login" in text or "登录" in text):
                continue
            action = next((a for a in (feat.get("actions") or [])
                           if "login" in str(a.get("path", "")).lower()
                           or "登录" in str(a.get("label", ""))), None)
            if not action:
                continue
            table = feat.get("entity") or feat.get("key")
            fields = {str(f.get("name")) for f in feat.get("fields", [])}
            # 账号字段名严格按规格（可能是 student_id / username / email 等），禁止硬编码 username
            user_field = next((str(f.get("name")) for f in (feat.get("fields") or [])
                               if str(f.get("name") or "").lower() not in
                               ("password", "captcha", "code", "verify_code", "id")), "username")
            # 预置合法账号（演示密码 Admin1234）
            if not db.first(table, **{user_field: "admin"}):
                row = {user_field: "admin",
                       "password": hashlib.sha256(b"Admin1234").hexdigest(),
                       "role": "管理员"}
                for extra in fields - {user_field, "password", "captcha", "role", "id"}:
                    row[extra] = "test"
                db.put(table, row)
            body = {user_field: "admin", "password": "Admin1234"}
            if "captcha" in fields:
                body["captcha"] = "8888"
            status, data = call(str(action.get("method", "POST")).upper(),
                                action["path"], body)
            self.assertEqual(status, 200, "正确凭据应登录成功：%s" % (data,))
            self.assertTrue(isinstance(data, dict) and data.get("ok"),
                            "登录应返回 ok=True：%s" % (data,))
            bad = dict(body, password="WrongPass999")
            status2, data2 = call(str(action.get("method", "POST")).upper(),
                                  action["path"], bad)
            self.assertGreaterEqual(status2, 400, "错误密码必须被拒绝")
            self.assertLess(status2, 500, "错误密码应返回 4xx，不能崩溃：%s" % (data2,))
            return
