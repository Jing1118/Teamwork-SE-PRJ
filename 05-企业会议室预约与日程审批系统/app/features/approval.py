"""日程审批流转 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'approval', 'label': '日程审批流转', 'entity': 'approval', 'desc': '字段：会议主题、审批人、备注、状态；审批通过预约', 'business_rules': ['输入合法性校验通过后才执行「日程审批流转」业务处理'], 'acceptance': ['字段：会议主题、审批人、备注、状态'], 'review_notes': [], 'fields': [{'name': 'topic', 'label': '会议主题', 'type': 'text', 'required': True}, {'name': 'approver', 'label': '审批人', 'type': 'text', 'required': True}, {'name': 'remark', 'label': '备注', 'type': 'textarea', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待审批', '已通过', '已取消']}], 'actions': [{'key': 'action', 'label': '审批通过', 'method': 'PUT', 'path': '/api/approval/approve/<id>', 'desc': '审批通过当前申请并将状态更新为已通过。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['topic', 'approver']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['topic', 'approver', 'remark', 'status']}
    return db.put('approval', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('approval', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['topic', 'approver', 'remark', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('approval', **cond) if cond else None


def _action_0(params, query, body):
    """PUT /api/approval/approve/<id> — 审批通过"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['topic', 'approver', 'remark', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已通过'}.items():
        patch[_k] = _v
    db.put('approval', patch, id=row['id'])
    updated = db.first('approval', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '审批通过成功（当前状态：已通过）', 'action': 'action'}


def register(registry):
    registry.add('PUT', '/api/approval/approve/<id>', _action_0)

