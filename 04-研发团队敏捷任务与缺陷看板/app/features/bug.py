"""缺陷工单跟踪 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'bug', 'label': '缺陷工单跟踪', 'entity': 'bug', 'desc': '字段：缺陷标题、负责人、描述、紧急程度、状态；提交缺陷与关闭验收', 'business_rules': ['输入合法性校验通过后才执行「缺陷工单跟踪」业务处理'], 'acceptance': ['字段：缺陷标题、负责人、描述、紧急程度、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '缺陷标题', 'type': 'text', 'required': True}, {'name': 'owner', 'label': '负责人', 'type': 'text', 'required': True}, {'name': 'description', 'label': '描述', 'type': 'textarea', 'required': False}, {'name': 'urgency', 'label': '紧急程度', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待修复', '修复中', '待验收', '已关闭']}], 'actions': [{'key': 'action', 'label': '提交缺陷', 'method': 'POST', 'path': '/api/bug/report', 'desc': '提交新缺陷工单并进入待修复队列。', 'inputs': ['title', 'owner', 'description', 'urgency', 'status']}, {'key': 'action', 'label': '关闭验收', 'method': 'PUT', 'path': '/api/bug/close/<id>', 'desc': '验收修复结果并将缺陷状态流转为已关闭。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['title', 'owner']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'owner', 'description', 'urgency', 'status']}
    return db.put('bug', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('bug', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['title', 'owner', 'description', 'urgency', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('bug', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/bug/report — 提交缺陷"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'owner', 'description', 'urgency', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '待修复'
    exists = db.first('bug', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('bug', id=rid), 'created': True, 'message': '提交缺陷成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/bug/close/<id> — 关闭验收"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['title', 'owner', 'description', 'urgency', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已关闭'}.items():
        patch[_k] = _v
    db.put('bug', patch, id=row['id'])
    updated = db.first('bug', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '关闭验收成功（当前状态：已关闭）', 'action': 'action'}


def register(registry):
    registry.add('POST', '/api/bug/report', _action_0)
    registry.add('PUT', '/api/bug/close/<id>', _action_1)

