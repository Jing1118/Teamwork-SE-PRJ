"""通用 SQLite 数据层：按 DesignSpec 建表 + CRUD 辅助 + 默认管理员初始化。"""
import hashlib
import json
import os
import sqlite3
import time

BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DB_PATH = os.environ.get("APP_DB") or os.path.join(BASE, "data", "app.db")
SCHEMA = {'mode': 'generic', 'version': 'DESIGN-SPEC-GENERIC-V1', 'generated_at': '2026-12-29 19:16:56', 'project': {'name': '高校实验室设备报修与巡检系统', 'goal': '按《高校实验室设备报修与巡检系统》评审出的功能点生成业务应用，覆盖：故障报修工单、实验设备台账、例行安全巡检', 'users': ['本地用户'], 'scope_note': '离线规则引擎按 SRS 的 FR 描述/流程/业务规则/验收标准生成实体、业务动作与页面；不是通用 CRUD 模板。'}, 'design_profile': {'archetype': 'kanban_ticket', 'benchmark': '对标 Jira / Linear / 飞书项目工单看板', 'layout_mode': 'pro_sidebar', 'primary_view': 'kanban', 'view_label': '状态看板视图', 'hero_tagline': '按处理状态分列泳道看板 + 优先级徽标与一键流转'}, 'seed_data': {'repair_order': [{'device_name': '高精度数字示波器', 'reporter': '张明远', 'description': '开机后屏幕无信号输出，需排查电源模块', 'urgency': '高', 'status': '待受理'}, {'device_name': '高速冷冻离心机', 'reporter': '林思琪', 'description': '高转速运行存在异常震动，需校准轴承', 'urgency': '中', 'status': '维修中'}, {'device_name': '傅里叶红外光谱仪', 'reporter': '王建华', 'description': '传感器读数漂移，需重新标定', 'urgency': '低', 'status': '已完成'}], 'equipment': [{'device_name': '高精度数字示波器', 'asset_code': 'LAB-2026-001', 'lab_name': '电子信息工程实验室 205', 'status': '正常运行'}, {'device_name': '高速冷冻离心机', 'asset_code': 'LAB-2026-002', 'lab_name': '生物化工实验室 108', 'status': '待维修'}, {'device_name': '傅里叶红外光谱仪', 'asset_code': 'LAB-2026-003', 'lab_name': '智能控制实验室 302', 'status': '已报废'}], 'inspection': [{'lab_name': '电子信息工程实验室 205', 'inspector': '张明远', 'inspect_date': '2026-12-20', 'status': '正常'}, {'lab_name': '生物化工实验室 108', 'inspector': '林思琪', 'inspect_date': '2026-12-21', 'status': '发现隐患'}, {'lab_name': '智能控制实验室 302', 'inspector': '王建华', 'inspect_date': '2026-12-22', 'status': '已整改'}]}, 'stack': {'backend': 'python-stdlib', 'db': 'sqlite3', 'frontend': 'vanilla-js', 'deps': []}, 'auth': False, 'features': [{'key': 'repair_order', 'label': '故障报修工单', 'entity': 'repair_order', 'desc': '字段：故障设备、报修人、故障描述、紧急程度、状态；提交报修与完工验收', 'business_rules': ['输入合法性校验通过后才执行「故障报修工单」业务处理'], 'acceptance': ['字段：故障设备、报修人、故障描述、紧急程度、状态'], 'review_notes': [], 'fields': [{'name': 'device_name', 'label': '故障设备', 'type': 'text', 'required': True}, {'name': 'reporter', 'label': '报修人', 'type': 'text', 'required': True}, {'name': 'description', 'label': '故障描述', 'type': 'textarea', 'required': False}, {'name': 'urgency', 'label': '紧急程度', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待受理', '维修中', '已完成', '已取消']}], 'actions': [{'key': 'action', 'label': '提交报修', 'method': 'POST', 'path': '/api/repair_order/submit', 'desc': '提交故障报修工单并自动进入待受理队列。', 'inputs': ['device_name', 'reporter', 'description', 'urgency', 'status']}, {'key': 'action', 'label': '完工验收', 'method': 'PUT', 'path': '/api/repair_order/finish/<id>', 'desc': '确认维修完工并将工单状态流转为已完成。', 'inputs': []}]}, {'key': 'equipment', 'label': '实验设备台账', 'entity': 'equipment', 'desc': '字段：设备名称、编号、所属实验室、状态；按需求免登录直达查询设备', 'business_rules': ['输入合法性校验通过后才执行「实验设备台账」业务处理'], 'acceptance': ['字段：设备名称、编号、所属实验室、状态'], 'review_notes': [], 'fields': [{'name': 'device_name', 'label': '设备名称', 'type': 'text', 'required': True}, {'name': 'asset_code', 'label': '编号', 'type': 'text', 'required': True}, {'name': 'lab_name', 'label': '所属实验室', 'type': 'text', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['正常运行', '待维修', '已报废']}], 'actions': [{'key': 'action', 'label': '查询设备', 'method': 'GET', 'path': '/api/equipment/search', 'desc': '按设备名称、编号或所属实验室快速模糊查询台账。', 'inputs': ['device_name', 'asset_code', 'lab_name']}]}, {'key': 'inspection', 'label': '例行安全巡检', 'entity': 'inspection', 'desc': '字段：实验室、巡检人、巡检日期、状态；提交巡检结论', 'business_rules': ['输入合法性校验通过后才执行「例行安全巡检」业务处理'], 'acceptance': ['字段：实验室、巡检人、巡检日期、状态'], 'review_notes': [], 'fields': [{'name': 'lab_name', 'label': '实验室', 'type': 'text', 'required': True}, {'name': 'inspector', 'label': '巡检人', 'type': 'text', 'required': True}, {'name': 'inspect_date', 'label': '巡检日期', 'type': 'date', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['正常', '发现隐患', '已整改']}], 'actions': [{'key': 'action', 'label': '提交巡检', 'method': 'POST', 'path': '/api/inspection/record', 'desc': '提交实验室安全巡检记录并保存巡检结论。', 'inputs': ['lab_name', 'inspector', 'inspect_date', 'status']}, {'key': 'action', 'label': '标记已整改', 'method': 'PUT', 'path': '/api/inspection/rectify/<id>', 'desc': '将存在隐患的巡检记录状态更新为已整改。', 'inputs': []}]}], 'feature_keys': ['repair_order', 'equipment', 'inspection'], 'entities': [{'name': 'repair_order', 'table': 'repair_order', 'desc': '故障报修工单', 'fields': [{'name': 'device_name', 'label': '故障设备', 'type': 'text', 'required': True}, {'name': 'reporter', 'label': '报修人', 'type': 'text', 'required': True}, {'name': 'description', 'label': '故障描述', 'type': 'textarea', 'required': False}, {'name': 'urgency', 'label': '紧急程度', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待受理', '维修中', '已完成', '已取消']}]}, {'name': 'equipment', 'table': 'equipment', 'desc': '实验设备台账', 'fields': [{'name': 'device_name', 'label': '设备名称', 'type': 'text', 'required': True}, {'name': 'asset_code', 'label': '编号', 'type': 'text', 'required': True}, {'name': 'lab_name', 'label': '所属实验室', 'type': 'text', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['正常运行', '待维修', '已报废']}]}, {'name': 'inspection', 'table': 'inspection', 'desc': '例行安全巡检', 'fields': [{'name': 'lab_name', 'label': '实验室', 'type': 'text', 'required': True}, {'name': 'inspector', 'label': '巡检人', 'type': 'text', 'required': True}, {'name': 'inspect_date', 'label': '巡检日期', 'type': 'date', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['正常', '发现隐患', '已整改']}]}], 'apis': [{'method': 'GET', 'path': '/api/health', 'desc': '健康检查'}, {'method': 'GET', 'path': '/api/meta', 'desc': '功能元信息'}, {'method': 'GET', 'path': '/api/repair_order', 'desc': '故障报修工单 列表'}, {'method': 'POST', 'path': '/api/repair_order', 'desc': '故障报修工单 新增'}, {'method': 'PUT', 'path': '/api/repair_order/<id>', 'desc': '故障报修工单 修改'}, {'method': 'DELETE', 'path': '/api/repair_order/<id>', 'desc': '故障报修工单 删除'}, {'method': 'POST', 'path': '/api/repair_order/submit', 'desc': '提交报修'}, {'method': 'PUT', 'path': '/api/repair_order/finish/<id>', 'desc': '完工验收'}, {'method': 'GET', 'path': '/api/equipment', 'desc': '实验设备台账 列表'}, {'method': 'POST', 'path': '/api/equipment', 'desc': '实验设备台账 新增'}, {'method': 'PUT', 'path': '/api/equipment/<id>', 'desc': '实验设备台账 修改'}, {'method': 'DELETE', 'path': '/api/equipment/<id>', 'desc': '实验设备台账 删除'}, {'method': 'GET', 'path': '/api/equipment/search', 'desc': '查询设备'}, {'method': 'GET', 'path': '/api/inspection', 'desc': '例行安全巡检 列表'}, {'method': 'POST', 'path': '/api/inspection', 'desc': '例行安全巡检 新增'}, {'method': 'PUT', 'path': '/api/inspection/<id>', 'desc': '例行安全巡检 修改'}, {'method': 'DELETE', 'path': '/api/inspection/<id>', 'desc': '例行安全巡检 删除'}, {'method': 'POST', 'path': '/api/inspection/record', 'desc': '提交巡检'}, {'method': 'PUT', 'path': '/api/inspection/rectify/<id>', 'desc': '标记已整改'}], 'pages': [{'name': '故障报修工单', 'route': '/#repair_order', 'desc': '字段：故障设备、报修人、故障描述、紧急程度、状态；提交报修与完工验收'}, {'name': '实验设备台账', 'route': '/#equipment', 'desc': '字段：设备名称、编号、所属实验室、状态；按需求免登录直达查询设备'}, {'name': '例行安全巡检', 'route': '/#inspection', 'desc': '字段：实验室、巡检人、巡检日期、状态；提交巡检结论'}], 'files': [{'path': 'main.py', 'responsibility': '启动入口'}, {'path': 'app/db.py', 'responsibility': 'SQLite 建表与通用 CRUD'}, {'path': 'app/registry.py', 'responsibility': '路由注册'}, {'path': 'app/server.py', 'responsibility': 'HTTP 服务与静态文件'}, {'path': 'web/index.html', 'responsibility': '通用数据管理界面'}, {'path': 'web/app.js', 'responsibility': '通用前端逻辑'}, {'path': 'web/style.css', 'responsibility': '样式'}, {'path': 'app/features/repair_order.py', 'responsibility': '故障报修工单 自定义动作/校验'}, {'path': 'app/features/equipment.py', 'responsibility': '实验设备台账 自定义动作/校验'}, {'path': 'app/features/inspection.py', 'responsibility': '例行安全巡检 自定义动作/校验'}], 'env': {'python': '>=3.9', 'sqlite': 'stdlib', 'ports': [8080]}, 'test_plan': [{'feature': 'repair_order', 'scope': '故障报修工单', 'cases': ['新增', '列表', '删除']}, {'feature': 'equipment', 'scope': '实验设备台账', 'cases': ['新增', '列表', '删除']}, {'feature': 'inspection', 'scope': '例行安全巡检', 'cases': ['新增', '列表', '删除']}], 'unsupported': [], 'source': 'offline'}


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
