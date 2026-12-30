"""活动报名记录 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'registration', 'label': '活动报名记录', 'entity': 'registration', 'desc': '字段：活动标题、申请人、报名日期、状态；管理报名记录', 'business_rules': ['输入合法性校验通过后才执行「活动报名记录」业务处理'], 'acceptance': ['字段：活动标题、申请人、报名日期、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '活动标题', 'type': 'text', 'required': True}, {'name': 'applicant', 'label': '申请人', 'type': 'text', 'required': True}, {'name': 'register_date', 'label': '报名日期', 'type': 'date', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['已报名', '已取消']}], 'actions': [{'key': 'action', 'label': '提交报名', 'method': 'POST', 'path': '/api/registration/submit', 'desc': '登记活动报名并写入有效报名记录。', 'inputs': ['title', 'applicant', 'register_date', 'status']}, {'key': 'action', 'label': '取消报名', 'method': 'PUT', 'path': '/api/registration/cancel/<id>', 'desc': '取消报名并将记录状态流转为已取消。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['title', 'applicant']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'applicant', 'register_date', 'status']}
    return db.put('registration', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('registration', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['title', 'applicant', 'register_date', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('registration', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/registration/submit — 提交报名"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'applicant', 'register_date', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '已报名'
    exists = db.first('registration', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('registration', id=rid), 'created': True, 'message': '提交报名成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/registration/cancel/<id> — 取消报名"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['title', 'applicant', 'register_date', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已取消'}.items():
        patch[_k] = _v
    db.put('registration', patch, id=row['id'])
    updated = db.first('registration', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '取消报名成功（当前状态：已取消）', 'action': 'action'}


def register(registry):
    registry.add('POST', '/api/registration/submit', _action_0)
    registry.add('PUT', '/api/registration/cancel/<id>', _action_1)

