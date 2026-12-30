"""社团活动管理 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'activity', 'label': '社团活动管理', 'entity': 'activity', 'desc': '字段：活动标题、地点、开始时间、人数容量、状态；发布与管理活动', 'business_rules': ['输入合法性校验通过后才执行「社团活动管理」业务处理'], 'acceptance': ['字段：活动标题、地点、开始时间、人数容量、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '活动标题', 'type': 'text', 'required': True}, {'name': 'location', 'label': '地点', 'type': 'text', 'required': True}, {'name': 'start_time', 'label': '开始时间', 'type': 'datetime', 'required': False}, {'name': 'capacity', 'label': '人数容量', 'type': 'number', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['报名中', '进行中', '已结束', '已取消']}], 'actions': [{'key': 'action', 'label': '发布活动', 'method': 'POST', 'path': '/api/activity/create', 'desc': '发布新的社团活动并默认置为报名中。', 'inputs': ['title', 'location', 'start_time', 'capacity', 'status']}, {'key': 'action', 'label': '取消活动', 'method': 'PUT', 'path': '/api/activity/cancel/<id>', 'desc': '将指定活动状态置为已取消。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['title', 'location']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'location', 'start_time', 'capacity', 'status']}
    return db.put('activity', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('activity', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['title', 'location', 'start_time', 'capacity', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('activity', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/activity/create — 发布活动"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'location', 'start_time', 'capacity', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '报名中'
    exists = db.first('activity', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('activity', id=rid), 'created': True, 'message': '发布活动成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/activity/cancel/<id> — 取消活动"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['title', 'location', 'start_time', 'capacity', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已取消'}.items():
        patch[_k] = _v
    db.put('activity', patch, id=row['id'])
    updated = db.first('activity', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '取消活动成功（当前状态：已取消）', 'action': 'action'}


def register(registry):
    registry.add('POST', '/api/activity/create', _action_0)
    registry.add('PUT', '/api/activity/cancel/<id>', _action_1)

