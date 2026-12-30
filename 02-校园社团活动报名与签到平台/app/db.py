"""通用 SQLite 数据层：按 DesignSpec 建表 + CRUD 辅助 + 默认管理员初始化。"""
import hashlib
import json
import os
import sqlite3
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("APP_DB") or os.path.join(BASE, "data", "app.db")
SCHEMA = {'mode': 'generic', 'version': 'DESIGN-SPEC-GENERIC-V1', 'generated_at': '2026-12-29 19:10:41', 'project': {'name': '校园社团活动报名与签到平台', 'goal': '按《校园社团活动报名与签到平台》评审出的功能点生成业务应用，覆盖：学生账号登录注册、社团活动管理、活动报名记录、消息通知中心', 'users': ['本地用户'], 'scope_note': '离线规则引擎按 SRS 的 FR 描述/流程/业务规则/验收标准生成实体、业务动作与页面；不是通用 CRUD 模板。'}, 'design_profile': {'archetype': 'card_feed', 'benchmark': '对标豆瓣 / Eventbrite / 小红书等成熟内容与活动门户', 'layout_mode': 'top_bar', 'primary_view': 'cards', 'view_label': '精选卡片视图', 'hero_tagline': '顶部导航 + 分类筛选 + 富信息业务卡片流与快捷操作'}, 'seed_data': {'activity': [{'title': 'AI 创新实验室招新宣讲', 'location': '8F 中区', 'start_time': '2026-12-20 09:00:00', 'capacity': 12, 'status': '报名中'}, {'title': 'Python 工程实战工作坊', 'location': '10F 西区', 'start_time': '2026-12-21 12:00:00', 'capacity': 28, 'status': '进行中'}, {'title': '开源硬件创客沙龙', 'location': '实验楼 A205', 'start_time': '2026-12-22 15:00:00', 'capacity': 45, 'status': '已结束'}], 'registration': [{'title': 'AI 创新实验室招新宣讲', 'applicant': '张明远', 'register_date': '2026-12-20', 'status': '已报名'}, {'title': 'Python 工程实战工作坊', 'applicant': '林思琪', 'register_date': '2026-12-21', 'status': '已取消'}, {'title': '开源硬件创客沙龙', 'applicant': '王建华', 'register_date': '2026-12-22', 'status': '已报名'}], 'notice': [{'title': '活动即将开始提醒', 'recipient': '张明远', 'content': '您报名的活动将于明日 09:00 准时开始，请提前签到入场。', 'status': '未读'}, {'title': '活动地点变更通知', 'recipient': '林思琪', 'content': '活动地点已调整至实验楼 A205，请注意查收。', 'status': '已读'}, {'title': '报名审核通过通知', 'recipient': '王建华', 'content': '您提交的申请已审核通过，欢迎按时参加。', 'status': '未读'}]}, 'stack': {'backend': 'python-stdlib', 'db': 'sqlite3', 'frontend': 'vanilla-js', 'deps': []}, 'auth': True, 'features': [{'key': 'user', 'label': '学生账号登录注册', 'entity': 'user', 'desc': '字段：学号、密码、角色；支持注册与登录', 'business_rules': ['输入合法性校验通过后才执行「学生账号登录注册」业务处理'], 'acceptance': ['正确密码登录成功并返回角色', '错误密码连续失败要被拒绝'], 'review_notes': [], 'fields': [{'name': 'student_id', 'label': '学号', 'type': 'text', 'required': True}, {'name': 'password', 'label': '密码', 'type': 'password', 'required': True}, {'name': 'role', 'label': '角色', 'type': 'text', 'required': False}], 'actions': [{'key': 'action', 'label': '登录校验', 'method': 'POST', 'path': '/api/user/login', 'desc': '按账号查单条用户并校验密码，错误密码返回 401。', 'inputs': ['student_id', 'password']}, {'key': 'action', 'label': '注册用户', 'method': 'POST', 'path': '/api/user/register', 'desc': '校验账号唯一性与密码规则后写入用户记录。', 'inputs': ['student_id', 'password']}]}, {'key': 'activity', 'label': '社团活动管理', 'entity': 'activity', 'desc': '字段：活动标题、地点、开始时间、人数容量、状态；发布与管理活动', 'business_rules': ['输入合法性校验通过后才执行「社团活动管理」业务处理'], 'acceptance': ['字段：活动标题、地点、开始时间、人数容量、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '活动标题', 'type': 'text', 'required': True}, {'name': 'location', 'label': '地点', 'type': 'text', 'required': True}, {'name': 'start_time', 'label': '开始时间', 'type': 'datetime', 'required': False}, {'name': 'capacity', 'label': '人数容量', 'type': 'number', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['报名中', '进行中', '已结束', '已取消']}], 'actions': [{'key': 'action', 'label': '发布活动', 'method': 'POST', 'path': '/api/activity/create', 'desc': '发布新的社团活动并默认置为报名中。', 'inputs': ['title', 'location', 'start_time', 'capacity', 'status']}, {'key': 'action', 'label': '取消活动', 'method': 'PUT', 'path': '/api/activity/cancel/<id>', 'desc': '将指定活动状态置为已取消。', 'inputs': []}]}, {'key': 'registration', 'label': '活动报名记录', 'entity': 'registration', 'desc': '字段：活动标题、申请人、报名日期、状态；管理报名记录', 'business_rules': ['输入合法性校验通过后才执行「活动报名记录」业务处理'], 'acceptance': ['字段：活动标题、申请人、报名日期、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '活动标题', 'type': 'text', 'required': True}, {'name': 'applicant', 'label': '申请人', 'type': 'text', 'required': True}, {'name': 'register_date', 'label': '报名日期', 'type': 'date', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['已报名', '已取消']}], 'actions': [{'key': 'action', 'label': '提交报名', 'method': 'POST', 'path': '/api/registration/submit', 'desc': '登记活动报名并写入有效报名记录。', 'inputs': ['title', 'applicant', 'register_date', 'status']}, {'key': 'action', 'label': '取消报名', 'method': 'PUT', 'path': '/api/registration/cancel/<id>', 'desc': '取消报名并将记录状态流转为已取消。', 'inputs': []}]}, {'key': 'notice', 'label': '消息通知中心', 'entity': 'notice', 'desc': '字段：通知标题、接收人、内容、状态；发送与标记已读', 'business_rules': ['输入合法性校验通过后才执行「消息通知中心」业务处理'], 'acceptance': ['字段：通知标题、接收人、内容、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '通知标题', 'type': 'text', 'required': True}, {'name': 'recipient', 'label': '接收人', 'type': 'text', 'required': True}, {'name': 'content', 'label': '内容', 'type': 'textarea', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['未读', '已读']}], 'actions': [{'key': 'action', 'label': '标记已读', 'method': 'PUT', 'path': '/api/notice/read/<id>', 'desc': '按通知 id 将状态更新为已读。', 'inputs': []}]}], 'feature_keys': ['user', 'activity', 'registration', 'notice'], 'entities': [{'name': 'user', 'table': 'user', 'desc': '学生账号登录注册', 'fields': [{'name': 'student_id', 'label': '学号', 'type': 'text', 'required': True}, {'name': 'password', 'label': '密码', 'type': 'password', 'required': True}, {'name': 'role', 'label': '角色', 'type': 'text', 'required': False}]}, {'name': 'activity', 'table': 'activity', 'desc': '社团活动管理', 'fields': [{'name': 'title', 'label': '活动标题', 'type': 'text', 'required': True}, {'name': 'location', 'label': '地点', 'type': 'text', 'required': True}, {'name': 'start_time', 'label': '开始时间', 'type': 'datetime', 'required': False}, {'name': 'capacity', 'label': '人数容量', 'type': 'number', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['报名中', '进行中', '已结束', '已取消']}]}, {'name': 'registration', 'table': 'registration', 'desc': '活动报名记录', 'fields': [{'name': 'title', 'label': '活动标题', 'type': 'text', 'required': True}, {'name': 'applicant', 'label': '申请人', 'type': 'text', 'required': True}, {'name': 'register_date', 'label': '报名日期', 'type': 'date', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['已报名', '已取消']}]}, {'name': 'notice', 'table': 'notice', 'desc': '消息通知中心', 'fields': [{'name': 'title', 'label': '通知标题', 'type': 'text', 'required': True}, {'name': 'recipient', 'label': '接收人', 'type': 'text', 'required': True}, {'name': 'content', 'label': '内容', 'type': 'textarea', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['未读', '已读']}]}], 'apis': [{'method': 'GET', 'path': '/api/health', 'desc': '健康检查'}, {'method': 'GET', 'path': '/api/meta', 'desc': '功能元信息'}, {'method': 'GET', 'path': '/api/user', 'desc': '学生账号登录注册 列表'}, {'method': 'POST', 'path': '/api/user', 'desc': '学生账号登录注册 新增'}, {'method': 'PUT', 'path': '/api/user/<id>', 'desc': '学生账号登录注册 修改'}, {'method': 'DELETE', 'path': '/api/user/<id>', 'desc': '学生账号登录注册 删除'}, {'method': 'POST', 'path': '/api/user/login', 'desc': '登录校验'}, {'method': 'POST', 'path': '/api/user/register', 'desc': '注册用户'}, {'method': 'GET', 'path': '/api/activity', 'desc': '社团活动管理 列表'}, {'method': 'POST', 'path': '/api/activity', 'desc': '社团活动管理 新增'}, {'method': 'PUT', 'path': '/api/activity/<id>', 'desc': '社团活动管理 修改'}, {'method': 'DELETE', 'path': '/api/activity/<id>', 'desc': '社团活动管理 删除'}, {'method': 'POST', 'path': '/api/activity/create', 'desc': '发布活动'}, {'method': 'PUT', 'path': '/api/activity/cancel/<id>', 'desc': '取消活动'}, {'method': 'GET', 'path': '/api/registration', 'desc': '活动报名记录 列表'}, {'method': 'POST', 'path': '/api/registration', 'desc': '活动报名记录 新增'}, {'method': 'PUT', 'path': '/api/registration/<id>', 'desc': '活动报名记录 修改'}, {'method': 'DELETE', 'path': '/api/registration/<id>', 'desc': '活动报名记录 删除'}, {'method': 'POST', 'path': '/api/registration/submit', 'desc': '提交报名'}, {'method': 'PUT', 'path': '/api/registration/cancel/<id>', 'desc': '取消报名'}, {'method': 'GET', 'path': '/api/notice', 'desc': '消息通知中心 列表'}, {'method': 'POST', 'path': '/api/notice', 'desc': '消息通知中心 新增'}, {'method': 'PUT', 'path': '/api/notice/<id>', 'desc': '消息通知中心 修改'}, {'method': 'DELETE', 'path': '/api/notice/<id>', 'desc': '消息通知中心 删除'}, {'method': 'PUT', 'path': '/api/notice/read/<id>', 'desc': '标记已读'}], 'pages': [{'name': '学生账号登录注册', 'route': '/#user', 'desc': '字段：学号、密码、角色；支持注册与登录'}, {'name': '社团活动管理', 'route': '/#activity', 'desc': '字段：活动标题、地点、开始时间、人数容量、状态；发布与管理活动'}, {'name': '活动报名记录', 'route': '/#registration', 'desc': '字段：活动标题、申请人、报名日期、状态；管理报名记录'}, {'name': '消息通知中心', 'route': '/#notice', 'desc': '字段：通知标题、接收人、内容、状态；发送与标记已读'}], 'files': [{'path': 'main.py', 'responsibility': '启动入口'}, {'path': 'app/db.py', 'responsibility': 'SQLite 建表与通用 CRUD'}, {'path': 'app/registry.py', 'responsibility': '路由注册'}, {'path': 'app/server.py', 'responsibility': 'HTTP 服务与静态文件'}, {'path': 'web/index.html', 'responsibility': '通用数据管理界面'}, {'path': 'web/app.js', 'responsibility': '通用前端逻辑'}, {'path': 'web/style.css', 'responsibility': '样式'}, {'path': 'app/features/user.py', 'responsibility': '学生账号登录注册 自定义动作/校验'}, {'path': 'app/features/activity.py', 'responsibility': '社团活动管理 自定义动作/校验'}, {'path': 'app/features/registration.py', 'responsibility': '活动报名记录 自定义动作/校验'}, {'path': 'app/features/notice.py', 'responsibility': '消息通知中心 自定义动作/校验'}], 'env': {'python': '>=3.9', 'sqlite': 'stdlib', 'ports': [8080]}, 'test_plan': [{'feature': 'user', 'scope': '学生账号登录注册', 'cases': ['新增', '列表', '删除']}, {'feature': 'activity', 'scope': '社团活动管理', 'cases': ['新增', '列表', '删除']}, {'feature': 'registration', 'scope': '活动报名记录', 'cases': ['新增', '列表', '删除']}, {'feature': 'notice', 'scope': '消息通知中心', 'cases': ['新增', '列表', '删除']}], 'unsupported': [], 'source': 'offline'}


def init(path=None):
    global DB_PATH
    if path:
        DB_PATH = os.path.abspath(path)
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    return DB_PATH


def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def _ident(name):
    if not isinstance(name, str) or not name.replace("_", "").isalnum() or name[0].isdigit():
        raise ValueError("非法标识符：%r" % (name,))
    return '"' + name + '"'


def _sql_type(field):
    return "REAL" if field.get("type") == "number" else ("INTEGER" if field.get("type") == "checkbox" else "TEXT")


def _valid_col(name):
    return isinstance(name, str) and name.replace("_", "").isalnum() and not name[0].isdigit()


def _ensure_columns(table, keys):
    """业务模块写入规格未声明的字段时自动加列，避免静默丢弃。

    开放规格下 AI 业务实现可能使用 design_spec 未列出的字段（如报名状态、
    签到时间）。SQLite 侧按实际写入键补列，任何项目都无需预先枚举字段。
    """
    keys = [k for k in (keys or []) if _valid_col(k)]
    if not keys:
        return
    conn = connect()
    try:
        have = {r[1] for r in conn.execute("PRAGMA table_info(%s)" % _ident(table))}
        for k in keys:
            if k in have:
                continue
            conn.execute("ALTER TABLE %s ADD COLUMN %s TEXT" % (_ident(table), _ident(k)))
            have.add(k)
        conn.commit()
    finally:
        conn.close()


def tables():
    """实体表 + 功能字段的并集（spec.entities 漏写字段时也能正确建列与读写）。"""
    merged = {}
    for e in SCHEMA.get("entities", []):
        if isinstance(e, dict) and (e.get("name") or e.get("table")):
            merged[str(e.get("table") or e.get("name"))] = list(e.get("fields") or [])
    for feat in SCHEMA.get("features", []):
        if not isinstance(feat, dict):
            continue
        tbl = feat.get("entity") or feat.get("key")
        if not tbl:
            continue
        existing = {f.get("name") for f in merged.setdefault(tbl, []) if isinstance(f, dict)}
        for f in (feat.get("fields") or []):
            if isinstance(f, dict) and f.get("name") and f["name"] not in existing:
                merged[tbl].append(f)
                existing.add(f["name"])
    # 交付工程内的 design_spec.json 是最终规格来源；内嵌 SCHEMA 落盘后若规格
    # 补齐了字段（如报名状态、签到时间），这里合并进来并由 init_db 自动加列。
    try:
        sp = os.path.join(BASE, "design_spec.json")
        if os.path.isfile(sp):
            with open(sp, encoding="utf-8") as fh:
                js = json.load(fh) or {}
            for e in js.get("entities", []):
                if not isinstance(e, dict):
                    continue
                tbl = str(e.get("table") or e.get("name") or "")
                if not tbl:
                    continue
                cur = merged.setdefault(tbl, [])
                names = {f.get("name") for f in cur if isinstance(f, dict)}
                for f in (e.get("fields") or []):
                    if isinstance(f, dict) and f.get("name") and f["name"] not in names:
                        cur.append(f)
                        names.add(f["name"])
    except Exception:  # noqa: BLE001
        pass
    return merged


def init_db():
    os.makedirs(os.path.dirname(DB_PATH) or ".", exist_ok=True)
    conn = connect()
    try:
        for table, fields in tables().items():
            cols = ['"id" INTEGER PRIMARY KEY AUTOINCREMENT']
            for f in fields:
                if f.get("name") in ("id", "created_at", "updated_at"):
                    continue
                cols.append('%s %s' % (_ident(f["name"]), _sql_type(f)))
            cols.append('"created_at" TEXT')
            cols.append('"updated_at" TEXT')
            conn.execute('CREATE TABLE IF NOT EXISTS %s (%s)' % (_ident(table), ", ".join(cols)))
            # 旧库升级：按最新 DesignSpec 补齐新增列
            have = {r[1] for r in conn.execute('PRAGMA table_info(%s)' % _ident(table)).fetchall()}
            for f in fields:
                nm = f.get("name")
                if nm and nm not in have and nm not in ("id", "created_at", "updated_at"):
                    conn.execute('ALTER TABLE %s ADD COLUMN %s %s' % (
                        _ident(table), _ident(nm), _sql_type(f)))
        # 为包含 password 字段的账号表自动预置默认管理员账号 admin / Admin1234（SHA-256 加密落库）
        now_str = time.strftime("%Y-%m-%d %H:%M:%S")
        admin_hash = hashlib.sha256(b"Admin1234").hexdigest()
        for table, fields in tables().items():
            fnames = [f.get("name") for f in fields if isinstance(f, dict) and f.get("name")]
            if "password" not in fnames:
                continue
            acct_col = next((c for c in ("username", "student_id", "account", "employee_id", "user_id") if c in fnames), None)
            if not acct_col:
                acct_col = next((c for c in fnames if c not in ("password", "role", "status", "captcha")), None)
            if not acct_col:
                continue
            exists = conn.execute(
                'SELECT 1 FROM %s WHERE %s = ? LIMIT 1' % (_ident(table), _ident(acct_col)),
                ("admin",),
            ).fetchone()
            if not exists:
                seed = {acct_col: "admin", "password": admin_hash, "created_at": now_str, "updated_at": now_str}
                if "role" in fnames:
                    seed["role"] = "管理员"
                if "status" in fnames:
                    seed["status"] = "启用"
                cols_s = ", ".join(_ident(k) for k in seed)
                qs_s = ", ".join("?" for _ in seed)
                conn.execute('INSERT INTO %s (%s) VALUES (%s)' % (_ident(table), cols_s, qs_s), list(seed.values()))
        # 首次启动自动灌入 design_spec.json 声明的领域样例数据（每张表仅在建库初始化时灌入一次，用户删除后重启不会复活）
        conn.execute('CREATE TABLE IF NOT EXISTS "_app_seed_meta" ("key" TEXT PRIMARY KEY, "done_at" TEXT)')
        seed_map = {}
        try:
            sp = os.path.join(BASE, "design_spec.json")
            if os.path.isfile(sp):
                with open(sp, encoding="utf-8") as fh:
                    seed_map = (json.load(fh) or {}).get("seed_data") or {}
        except Exception:  # noqa: BLE001
            seed_map = {}
        if not seed_map and isinstance(SCHEMA.get("seed_data"), dict):
            seed_map = SCHEMA.get("seed_data") or {}
        if isinstance(seed_map, dict):
            tbl_map = tables()
            for table, rows in seed_map.items():
                if table not in tbl_map or not isinstance(rows, list) or not rows:
                    continue
                fnames = {f.get("name") for f in tbl_map[table] if isinstance(f, dict) and f.get("name")}
                if "password" in fnames:
                    continue
                seed_key = "seed:" + table
                already = conn.execute('SELECT 1 FROM "_app_seed_meta" WHERE "key" = ? LIMIT 1', (seed_key,)).fetchone()
                if already:
                    continue
                cnt = conn.execute('SELECT COUNT(1) FROM %s' % _ident(table)).fetchone()[0]
                if cnt > 0:
                    conn.execute('INSERT OR REPLACE INTO "_app_seed_meta" ("key", "done_at") VALUES (?, ?)', (seed_key, now_str))
                    continue
                for r in rows[:6]:
                    if not isinstance(r, dict):
                        continue
                    item = {k: v for k, v in r.items() if k in fnames and v is not None}
                    if not item:
                        continue
                    item["created_at"] = now_str
                    item["updated_at"] = now_str
                    cols_s = ", ".join(_ident(k) for k in item)
                    qs_s = ", ".join("?" for _ in item)
                    conn.execute('INSERT INTO %s (%s) VALUES (%s)' % (_ident(table), cols_s, qs_s), list(item.values()))
                conn.execute('INSERT OR REPLACE INTO "_app_seed_meta" ("key", "done_at") VALUES (?, ?)', (seed_key, now_str))
        conn.commit()
    finally:
        conn.close()


def _table(name):
    if name not in tables():
        raise ValueError("未知表：%s" % name)
    return name


_OP_MAP = {"__contains": "LIKE", "__gte": ">=", "__lte": "<=",
           "__gt": ">", "__lt": "<", "__ne": "!="}
_OP_SUFFIXES = tuple(sorted(_OP_MAP, key=len, reverse=True))


def _table_columns(table):
    """返回 SQLite 表的真实列名集合（含运行期 _ensure_columns 新增列）。"""
    cols = {f["name"] for f in tables()[table]}
    cols.add("id")
    try:
        conn = connect()
        try:
            for r in conn.execute("PRAGMA table_info(%s)" % _ident(table)).fetchall():
                cols.add(r[1])
        finally:
            conn.close()
    except Exception:
        pass
    return cols


def list_rows(table, filters=None, limit=300):
    """按字段过滤。支持 __contains/__gte/__lte/__gt/__lt/__ne；支持动态补列过滤。"""
    table = _table(table)
    fields = _table_columns(table)
    where, args = [], []
    for key, value in (filters or {}).items():
        if value in (None, ""):
            continue
        op, col = "=", key
        for suf in _OP_SUFFIXES:
            if key.endswith(suf):
                col, op = key[:-len(suf)], _OP_MAP[suf]
                break
        if col not in fields and col == (table + "_id") and "id" in fields:
            col = "id"
        if col not in fields:
            continue
        if op == "LIKE":
            where.append("%s LIKE ?" % _ident(col))
            args.append("%" + str(value) + "%")
        else:
            where.append("%s %s ?" % (_ident(col), op))
            args.append(value)
    sql = "SELECT * FROM %s" % _ident(table)
    if where:
        sql += " WHERE " + " AND ".join(where)
    sql += " ORDER BY id DESC LIMIT ?"
    args.append(int(limit))
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, args).fetchall()]
    finally:
        conn.close()


def get_row(table, row_id):
    table = _table(table)
    conn = connect()
    try:
        row = conn.execute("SELECT * FROM %s WHERE id = ?" % _ident(table), (row_id,)).fetchone()
        return dict(row) if row else None
    finally:
        conn.close()


def insert_row(table, data):
    table = _table(table)
    fields = {f["name"]: f for f in tables()[table]}
    extra = [k for k in (data or {}) if k not in fields and _valid_col(k)]
    if extra:
        _ensure_columns(table, extra)
        for k in extra:
            fields[k] = {"name": k, "type": "text"}
    now = time.strftime("%Y-%m-%d %H:%M:%S")
    values = {}
    for key, value in (data or {}).items():
        if key in fields:
            values[key] = value
    values["created_at"] = values.get("created_at") or now
    values["updated_at"] = now
    cols = list(values.keys())
    conn = connect()
    try:
        cur = conn.execute(
            "INSERT INTO %s (%s) VALUES (%s)" % (
                _ident(table), ", ".join(_ident(c) for c in cols),
                ", ".join("?" for _ in cols)),
            [values[c] for c in cols])
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


def update_row(table, row_id, data):
    table = _table(table)
    fields = {f["name"]: f for f in tables()[table]}
    extra = [k for k in (data or {}) if k not in fields and _valid_col(k)]
    if extra:
        _ensure_columns(table, extra)
        for k in extra:
            fields[k] = {"name": k, "type": "text"}
    values = {k: v for k, v in (data or {}).items() if k in fields}
    if not values:
        return False
    values["updated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    cols = list(values.keys())
    conn = connect()
    try:
        conn.execute(
            "UPDATE %s SET %s WHERE id = ?" % (
                _ident(table), ", ".join("%s = ?" % _ident(c) for c in cols)),
            [values[c] for c in cols] + [row_id])
        conn.commit()
        return True
    finally:
        conn.close()


def delete_row(table, row_id):
    table = _table(table)
    conn = connect()
    try:
        conn.execute("DELETE FROM %s WHERE id = ?" % _ident(table), (row_id,))
        conn.commit()
        return True
    finally:
        conn.close()


def query(sql, params=()):
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()


def execute(sql, params=()):
    conn = connect()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()


# --- 面向 LLM 的极简稳定 API（签名固定，推荐 feature 模块只用这三个） ---
def all_rows(table, limit=300):
    """取某表的全部记录，返回 list[dict]。table 为 spec 里的 entity key。"""
    return list_rows(table, None, limit)


def find(table, **filters):
    """按任意字段过滤，返回 list[dict]。例：find('user', username='admin')。"""
    return list_rows(table, filters or None)


def first(table, **filters):
    """按字段过滤，返回第一条 dict 或 None。查单个对象（如按用户名找用户）用它。"""
    rows = list_rows(table, filters or None, limit=1)
    return rows[0] if rows else None


def put(table, data, id=None):
    """写入一条记录：id 为空则新增，否则更新该 id。返回记录 id。"""
    if id is None:
        return insert_row(table, data)
    update_row(table, id, data)
    return id


def remove(table, id=None, **filters):
    """删除记录：传 id 优先，否则按字段过滤；返回删除条数。"""
    table = _table(table)
    where, args = [], []
    if id not in (None, ""):
        where.append("id = ?")
        args.append(id)
    fields = _table_columns(table)
    for k, v in (filters or {}).items():
        if k in fields and v not in (None, ""):
            where.append("%s = ?" % _ident(k))
            args.append(v)
    if not where:
        return 0
    conn = connect()
    try:
        cur = conn.execute("DELETE FROM %s WHERE %s" % (_ident(table), " AND ".join(where)), args)
        conn.commit()
        return cur.rowcount
    finally:
        conn.close()
