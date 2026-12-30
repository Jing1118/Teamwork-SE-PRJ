"""例行安全巡检 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'inspection', 'label': '例行安全巡检', 'entity': 'inspection', 'desc': '字段：实验室、巡检人、巡检日期、状态；提交巡检结论', 'business_rules': ['输入合法性校验通过后才执行「例行安全巡检」业务处理'], 'acceptance': ['字段：实验室、巡检人、巡检日期、状态'], 'review_notes': [], 'fields': [{'name': 'lab_name', 'label': '实验室', 'type': 'text', 'required': True}, {'name': 'inspector', 'label': '巡检人', 'type': 'text', 'required': True}, {'name': 'inspect_date', 'label': '巡检日期', 'type': 'date', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['正常', '发现隐患', '已整改']}], 'actions': [{'key': 'action', 'label': '提交巡检', 'method': 'POST', 'path': '/api/inspection/record', 'desc': '提交实验室安全巡检记录并保存巡检结论。', 'inputs': ['lab_name', 'inspector', 'inspect_date', 'status']}, {'key': 'action', 'label': '标记已整改', 'method': 'PUT', 'path': '/api/inspection/rectify/<id>', 'desc': '将存在隐患的巡检记录状态更新为已整改。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['lab_name', 'inspector']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['lab_name', 'inspector', 'inspect_date', 'status']}
    return db.put('inspection', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('inspection', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['lab_name', 'inspector', 'inspect_date', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('inspection', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/inspection/record — 提交巡检"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['lab_name', 'inspector', 'inspect_date', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '正常'
    exists = db.first('inspection', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('inspection', id=rid), 'created': True, 'message': '提交巡检成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/inspection/rectify/<id> — 标记已整改"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['lab_name', 'inspector', 'inspect_date', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已整改'}.items():
        patch[_k] = _v
    db.put('inspection', patch, id=row['id'])
    updated = db.first('inspection', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '标记已整改成功（当前状态：已整改）', 'action': 'action'}


def register(registry):
    registry.add('POST', '/api/inspection/record', _action_0)
    registry.add('PUT', '/api/inspection/rectify/<id>', _action_1)

