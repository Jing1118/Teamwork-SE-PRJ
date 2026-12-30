"""通用 SQLite 数据层：按 DesignSpec 建表 + CRUD 辅助 + 默认管理员初始化。"""
import hashlib
import json
import os
import sqlite3
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("APP_DB") or os.path.join(BASE, "data", "app.db")
SCHEMA = {'mode': 'generic', 'version': 'DESIGN-SPEC-GENERIC-V1', 'generated_at': '2026-12-29 19:21:46', 'project': {'name': '研发团队敏捷任务与缺陷看板', 'goal': '按《研发团队敏捷任务与缺陷看板》评审出的功能点生成业务应用，覆盖：研发成员登录、迭代任务看板、缺陷工单跟踪', 'users': ['本地用户'], 'scope_note': '离线规则引擎按 SRS 的 FR 描述/流程/业务规则/验收标准生成实体、业务动作与页面；不是通用 CRUD 模板。'}, 'design_profile': {'archetype': 'kanban_ticket', 'benchmark': '对标 Jira / Linear / 飞书项目工单看板', 'layout_mode': 'pro_sidebar', 'primary_view': 'kanban', 'view_label': '状态看板视图', 'hero_tagline': '按处理状态分列泳道看板 + 优先级徽标与一键流转'}, 'seed_data': {'task': [{'title': '实现订单幂等校验与防重提交', 'owner': '张明远', 'priority': '高', 'status': '待开发'}, {'title': '上线看板状态流转功能', 'owner': '林思琪', 'priority': '中', 'status': '进行中'}, {'title': '完善自动化回归测试覆盖', 'owner': '王建华', 'priority': '低', 'status': '测试中'}], 'bug': [{'title': '高并发下单偶发重复扣库存', 'owner': '张明远', 'description': '按标准业务流程核验通过，各项指标符合要求。', 'urgency': '高', 'status': '待修复'}, {'title': '导出报表时中文文件名乱码', 'owner': '林思琪', 'description': '已与相关负责人确认排期细节，按计划推进。', 'urgency': '中', 'status': '修复中'}, {'title': '弱网环境下登录态未及时刷新', 'owner': '王建华', 'description': '需重点关注交付时间节点与质量复核。', 'urgency': '低', 'status': '待验收'}]}, 'stack': {'backend': 'python-stdlib', 'db': 'sqlite3', 'frontend': 'vanilla-js', 'deps': []}, 'auth': True, 'features': [{'key': 'user', 'label': '研发成员登录', 'entity': 'user', 'desc': '字段：账号、密码、部门；支持登录与注册', 'business_rules': ['输入合法性校验通过后才执行「研发成员登录」业务处理'], 'acceptance': ['正确密码登录成功并返回角色', '错误密码连续失败要被拒绝'], 'review_notes': [], 'fields': [{'name': 'username', 'label': '账号', 'type': 'text', 'required': True}, {'name': 'password', 'label': '密码', 'type': 'password', 'required': True}, {'name': 'department', 'label': '部门', 'type': 'text', 'required': False}], 'actions': [{'key': 'action', 'label': '登录校验', 'method': 'POST', 'path': '/api/user/login', 'desc': '按账号查单条用户并校验密码，错误密码返回 401。', 'inputs': ['username', 'password']}, {'key': 'action', 'label': '注册用户', 'method': 'POST', 'path': '/api/user/register', 'desc': '校验账号唯一性与密码规则后写入用户记录。', 'inputs': ['username', 'password']}]}, {'key': 'task', 'label': '迭代任务看板', 'entity': 'task', 'desc': '字段：任务标题、负责人、优先级、状态；跟踪研发任务并标记完成', 'business_rules': ['输入合法性校验通过后才执行「迭代任务看板」业务处理'], 'acceptance': ['字段：任务标题、负责人、优先级、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '任务标题', 'type': 'text', 'required': True}, {'name': 'owner', 'label': '负责人', 'type': 'text', 'required': True}, {'name': 'priority', 'label': '优先级', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待开发', '进行中', '测试中', '已完成']}], 'actions': [{'key': 'action', 'label': '标记完成', 'method': 'PUT', 'path': '/api/task/complete/<id>', 'desc': '将指定任务状态流转为已完成。', 'inputs': []}]}, {'key': 'bug', 'label': '缺陷工单跟踪', 'entity': 'bug', 'desc': '字段：缺陷标题、负责人、描述、紧急程度、状态；提交缺陷与关闭验收', 'business_rules': ['输入合法性校验通过后才执行「缺陷工单跟踪」业务处理'], 'acceptance': ['字段：缺陷标题、负责人、描述、紧急程度、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '缺陷标题', 'type': 'text', 'required': True}, {'name': 'owner', 'label': '负责人', 'type': 'text', 'required': True}, {'name': 'description', 'label': '描述', 'type': 'textarea', 'required': False}, {'name': 'urgency', 'label': '紧急程度', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待修复', '修复中', '待验收', '已关闭']}], 'actions': [{'key': 'action', 'label': '提交缺陷', 'method': 'POST', 'path': '/api/bug/report', 'desc': '提交新缺陷工单并进入待修复队列。', 'inputs': ['title', 'owner', 'description', 'urgency', 'status']}, {'key': 'action', 'label': '关闭验收', 'method': 'PUT', 'path': '/api/bug/close/<id>', 'desc': '验收修复结果并将缺陷状态流转为已关闭。', 'inputs': []}]}], 'feature_keys': ['user', 'task', 'bug'], 'entities': [{'name': 'user', 'table': 'user', 'desc': '研发成员登录', 'fields': [{'name': 'username', 'label': '账号', 'type': 'text', 'required': True}, {'name': 'password', 'label': '密码', 'type': 'password', 'required': True}, {'name': 'department', 'label': '部门', 'type': 'text', 'required': False}]}, {'name': 'task', 'table': 'task', 'desc': '迭代任务看板', 'fields': [{'name': 'title', 'label': '任务标题', 'type': 'text', 'required': True}, {'name': 'owner', 'label': '负责人', 'type': 'text', 'required': True}, {'name': 'priority', 'label': '优先级', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待开发', '进行中', '测试中', '已完成']}]}, {'name': 'bug', 'table': 'bug', 'desc': '缺陷工单跟踪', 'fields': [{'name': 'title', 'label': '缺陷标题', 'type': 'text', 'required': True}, {'name': 'owner', 'label': '负责人', 'type': 'text', 'required': True}, {'name': 'description', 'label': '描述', 'type': 'textarea', 'required': False}, {'name': 'urgency', 'label': '紧急程度', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待修复', '修复中', '待验收', '已关闭']}]}], 'apis': [{'method': 'GET', 'path': '/api/health', 'desc': '健康检查'}, {'method': 'GET', 'path': '/api/meta', 'desc': '功能元信息'}, {'method': 'GET', 'path': '/api/user', 'desc': '研发成员登录 列表'}, {'method': 'POST', 'path': '/api/user', 'desc': '研发成员登录 新增'}, {'method': 'PUT', 'path': '/api/user/<id>', 'desc': '研发成员登录 修改'}, {'method': 'DELETE', 'path': '/api/user/<id>', 'desc': '研发成员登录 删除'}, {'method': 'POST', 'path': '/api/user/login', 'desc': '登录校验'}, {'method': 'POST', 'path': '/api/user/register', 'desc': '注册用户'}, {'method': 'GET', 'path': '/api/task', 'desc': '迭代任务看板 列表'}, {'method': 'POST', 'path': '/api/task', 'desc': '迭代任务看板 新增'}, {'method': 'PUT', 'path': '/api/task/<id>', 'desc': '迭代任务看板 修改'}, {'method': 'DELETE', 'path': '/api/task/<id>', 'desc': '迭代任务看板 删除'}, {'method': 'PUT', 'path': '/api/task/complete/<id>', 'desc': '标记完成'}, {'method': 'GET', 'path': '/api/bug', 'desc': '缺陷工单跟踪 列表'}, {'method': 'POST', 'path': '/api/bug', 'desc': '缺陷工单跟踪 新增'}, {'method': 'PUT', 'path': '/api/bug/<id>', 'desc': '缺陷工单跟踪 修改'}, {'method': 'DELETE', 'path': '/api/bug/<id>', 'desc': '缺陷工单跟踪 删除'}, {'method': 'POST', 'path': '/api/bug/report', 'desc': '提交缺陷'}, {'method': 'PUT', 'path': '/api/bug/close/<id>', 'desc': '关闭验收'}], 'pages': [{'name': '研发成员登录', 'route': '/#user', 'desc': '字段：账号、密码、部门；支持登录与注册'}, {'name': '迭代任务看板', 'route': '/#task', 'desc': '字段：任务标题、负责人、优先级、状态；跟踪研发任务并标记完成'}, {'name': '缺陷工单跟踪', 'route': '/#bug', 'desc': '字段：缺陷标题、负责人、描述、紧急程度、状态；提交缺陷与关闭验收'}], 'files': [{'path': 'main.py', 'responsibility': '启动入口'}, {'path': 'app/db.py', 'responsibility': 'SQLite 建表与通用 CRUD'}, {'path': 'app/registry.py', 'responsibility': '路由注册'}, {'path': 'app/server.py', 'responsibility': 'HTTP 服务与静态文件'}, {'path': 'web/index.html', 'responsibility': '通用数据管理界面'}, {'path': 'web/app.js', 'responsibility': '通用前端逻辑'}, {'path': 'web/style.css', 'responsibility': '样式'}, {'path': 'app/features/user.py', 'responsibility': '研发成员登录 自定义动作/校验'}, {'path': 'app/features/task.py', 'responsibility': '迭代任务看板 自定义动作/校验'}, {'path': 'app/features/bug.py', 'responsibility': '缺陷工单跟踪 自定义动作/校验'}], 'env': {'python': '>=3.9', 'sqlite': 'stdlib', 'ports': [8080]}, 'test_plan': [{'feature': 'user', 'scope': '研发成员登录', 'cases': ['新增', '列表', '删除']}, {'feature': 'task', 'scope': '迭代任务看板', 'cases': ['新增', '列表', '删除']}, {'feature': 'bug', 'scope': '缺陷工单跟踪', 'cases': ['新增', '列表', '删除']}], 'unsupported': [], 'source': 'offline'}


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
