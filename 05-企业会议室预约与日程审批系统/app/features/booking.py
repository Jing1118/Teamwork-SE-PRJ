"""会议预约申请 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'booking', 'label': '会议预约申请', 'entity': 'booking', 'desc': '字段：会议室、申请人、会议主题、开始时间、状态；发起预约与取消预约', 'business_rules': ['输入合法性校验通过后才执行「会议预约申请」业务处理'], 'acceptance': ['字段：会议室、申请人、会议主题、开始时间、状态'], 'review_notes': [], 'fields': [{'name': 'room_name', 'label': '会议室', 'type': 'text', 'required': True}, {'name': 'applicant', 'label': '申请人', 'type': 'text', 'required': True}, {'name': 'topic', 'label': '会议主题', 'type': 'text', 'required': False}, {'name': 'start_time', 'label': '开始时间', 'type': 'datetime', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待审批', '已通过', '已取消']}], 'actions': [{'key': 'action', 'label': '发起预约', 'method': 'POST', 'path': '/api/booking/reserve', 'desc': '提交会议室预约申请并写入日程排期（默认待审批）。', 'inputs': ['room_name', 'applicant', 'topic', 'start_time', 'status']}, {'key': 'action', 'label': '取消预约', 'method': 'PUT', 'path': '/api/booking/cancel/<id>', 'desc': '取消已有预约并释放对应空间时段。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['room_name', 'applicant']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['room_name', 'applicant', 'topic', 'start_time', 'status']}
    return db.put('booking', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('booking', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['room_name', 'applicant', 'topic', 'start_time', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('booking', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/booking/reserve — 发起预约"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['room_name', 'applicant', 'topic', 'start_time', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '待审批'
    exists = db.first('booking', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('booking', id=rid), 'created': True, 'message': '发起预约成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/booking/cancel/<id> — 取消预约"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['room_name', 'applicant', 'topic', 'start_time', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已取消'}.items():
        patch[_k] = _v
    db.put('booking', patch, id=row['id'])
    updated = db.first('booking', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '取消预约成功（当前状态：已取消）', 'action': 'action'}


def register(registry):
    registry.add('POST', '/api/booking/reserve', _action_0)
    registry.add('PUT', '/api/booking/cancel/<id>', _action_1)

