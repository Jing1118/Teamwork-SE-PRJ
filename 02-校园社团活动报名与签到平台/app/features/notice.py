"""消息通知中心 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'notice', 'label': '消息通知中心', 'entity': 'notice', 'desc': '字段：通知标题、接收人、内容、状态；发送与标记已读', 'business_rules': ['输入合法性校验通过后才执行「消息通知中心」业务处理'], 'acceptance': ['字段：通知标题、接收人、内容、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '通知标题', 'type': 'text', 'required': True}, {'name': 'recipient', 'label': '接收人', 'type': 'text', 'required': True}, {'name': 'content', 'label': '内容', 'type': 'textarea', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['未读', '已读']}], 'actions': [{'key': 'action', 'label': '标记已读', 'method': 'PUT', 'path': '/api/notice/read/<id>', 'desc': '按通知 id 将状态更新为已读。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['title', 'recipient']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'recipient', 'content', 'status']}
    return db.put('notice', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('notice', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['title', 'recipient', 'content', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('notice', **cond) if cond else None


def _action_0(params, query, body):
    """PUT /api/notice/read/<id> — 标记已读"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['title', 'recipient', 'content', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已读'}.items():
        patch[_k] = _v
    db.put('notice', patch, id=row['id'])
    updated = db.first('notice', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '标记已读成功（当前状态：已读）', 'action': 'action'}


def register(registry):
    registry.add('PUT', '/api/notice/read/<id>', _action_0)

