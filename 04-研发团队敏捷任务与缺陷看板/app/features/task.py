"""迭代任务看板 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'task', 'label': '迭代任务看板', 'entity': 'task', 'desc': '字段：任务标题、负责人、优先级、状态；跟踪研发任务并标记完成', 'business_rules': ['输入合法性校验通过后才执行「迭代任务看板」业务处理'], 'acceptance': ['字段：任务标题、负责人、优先级、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '任务标题', 'type': 'text', 'required': True}, {'name': 'owner', 'label': '负责人', 'type': 'text', 'required': True}, {'name': 'priority', 'label': '优先级', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待开发', '进行中', '测试中', '已完成']}], 'actions': [{'key': 'action', 'label': '标记完成', 'method': 'PUT', 'path': '/api/task/complete/<id>', 'desc': '将指定任务状态流转为已完成。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['title', 'owner']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'owner', 'priority', 'status']}
    return db.put('task', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('task', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['title', 'owner', 'priority', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('task', **cond) if cond else None


def _action_0(params, query, body):
    """PUT /api/task/complete/<id> — 标记完成"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['title', 'owner', 'priority', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已完成'}.items():
        patch[_k] = _v
    db.put('task', patch, id=row['id'])
    updated = db.first('task', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '标记完成成功（当前状态：已完成）', 'action': 'action'}


def register(registry):
    registry.add('PUT', '/api/task/complete/<id>', _action_0)

