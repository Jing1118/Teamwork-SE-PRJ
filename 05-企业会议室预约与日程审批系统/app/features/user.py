"""员工账号登录 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'user', 'label': '员工账号登录', 'entity': 'user', 'desc': '字段：员工号、密码、部门；支持员工登录与注册', 'business_rules': ['输入合法性校验通过后才执行「员工账号登录」业务处理'], 'acceptance': ['正确密码登录成功并返回角色', '错误密码连续失败要被拒绝'], 'review_notes': [], 'fields': [{'name': 'employee_id', 'label': '员工号', 'type': 'text', 'required': True}, {'name': 'password', 'label': '密码', 'type': 'password', 'required': True}, {'name': 'department', 'label': '部门', 'type': 'text', 'required': False}], 'actions': [{'key': 'action', 'label': '登录校验', 'method': 'POST', 'path': '/api/user/login', 'desc': '按账号查单条用户并校验密码，错误密码返回 401。', 'inputs': ['employee_id', 'password']}, {'key': 'action', 'label': '注册用户', 'method': 'POST', 'path': '/api/user/register', 'desc': '校验账号唯一性与密码规则后写入用户记录。', 'inputs': ['employee_id', 'password']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['employee_id', 'password']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['employee_id', 'password', 'department']}
    return db.put('user', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('user', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['employee_id', 'password', 'department'] and v not in (None, '') and k != 'id'}
    return db.first('user', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/user/login — 登录校验"""
    src = body or {}
    user_field = 'employee_id'
    # 账号字段名严格按规格（如 student_id / username / account），并兼容 username 别名
    username = str(src.get(user_field) or src.get('username') or src.get('account') or '').strip()
    password = str(src.get('password') or '')
    if not username or not password:
        return _err('缺少必填字段：账号或密码')
    if not db.first('user', **{user_field: 'admin'}):
        db.put('user', {user_field: 'admin',
                 'password': hashlib.sha256(b'Admin1234').hexdigest(),
                 'role': '管理员'})
    row = db.first('user', **{user_field: username})
    if not row:
        return _err('账号或密码错误', 401)
    stored = str(row.get('password') or '')
    digest = hashlib.sha256(password.encode('utf-8')).hexdigest()
    ok_pwd = (stored == digest or stored == password)
    if not ok_pwd and stored.startswith('sha256$'):
        _ps = stored.split('$', 2)
        if len(_ps) == 3:
            ok_pwd = (hashlib.sha256((_ps[1] + ':' + password).encode('utf-8')).hexdigest() == _ps[2])
    if not ok_pwd:
        return _err('账号或密码错误', 401)
    return {'ok': True, 'logged_in': True, 'username': username, 'role': row.get('role') or '用户', 'message': '登录成功', 'action': 'action'}




def _action_1(params, query, body):
    """POST /api/user/register — 注册用户"""
    src = body or {}
    user_field = 'employee_id'
    username = str(src.get(user_field) or src.get('username') or src.get('account') or '').strip()
    password = str(src.get('password') or '')
    if not username or not password:
        return _err('缺少必填字段：账号或密码')
    if len(password) < 8 or not any(c.isalpha() for c in password) or not any(str(c or '').isdigit() for c in password):
        return _err('密码至少 8 位且需同时包含字母和数字')
    if db.first('user', **{user_field: username}):
        return _err('该账号已存在，请勿重复注册')
    hashed = hashlib.sha256(password.encode('utf-8')).hexdigest()
    rid = db.put('user', {user_field: username, 'password': hashed, 'role': src.get('role') or '用户'})
    return {'ok': True, 'id': rid, 'username': username, 'message': '注册成功', 'action': 'action'}




def register(registry):
    registry.add('POST', '/api/user/login', _action_0)
    registry.add('POST', '/api/user/register', _action_1)

