"""故障报修工单 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'repair_order', 'label': '故障报修工单', 'entity': 'repair_order', 'desc': '字段：故障设备、报修人、故障描述、紧急程度、状态；提交报修与完工验收', 'business_rules': ['输入合法性校验通过后才执行「故障报修工单」业务处理'], 'acceptance': ['字段：故障设备、报修人、故障描述、紧急程度、状态'], 'review_notes': [], 'fields': [{'name': 'device_name', 'label': '故障设备', 'type': 'text', 'required': True}, {'name': 'reporter', 'label': '报修人', 'type': 'text', 'required': True}, {'name': 'description', 'label': '故障描述', 'type': 'textarea', 'required': False}, {'name': 'urgency', 'label': '紧急程度', 'type': 'select', 'required': False, 'options': ['高', '中', '低']}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待受理', '维修中', '已完成', '已取消']}], 'actions': [{'key': 'action', 'label': '提交报修', 'method': 'POST', 'path': '/api/repair_order/submit', 'desc': '提交故障报修工单并自动进入待受理队列。', 'inputs': ['device_name', 'reporter', 'description', 'urgency', 'status']}, {'key': 'action', 'label': '完工验收', 'method': 'PUT', 'path': '/api/repair_order/finish/<id>', 'desc': '确认维修完工并将工单状态流转为已完成。', 'inputs': []}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['device_name', 'reporter']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['device_name', 'reporter', 'description', 'urgency', 'status']}
    return db.put('repair_order', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('repair_order', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['device_name', 'reporter', 'description', 'urgency', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('repair_order', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/repair_order/submit — 提交报修"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['device_name', 'reporter', 'description', 'urgency', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '待受理'
    exists = db.first('repair_order', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('repair_order', id=rid), 'created': True, 'message': '提交报修成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/repair_order/finish/<id> — 完工验收"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['device_name', 'reporter', 'description', 'urgency', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已完成'}.items():
        patch[_k] = _v
    db.put('repair_order', patch, id=row['id'])
    updated = db.first('repair_order', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '完工验收成功（当前状态：已完成）', 'action': 'action'}


def register(registry):
    registry.add('POST', '/api/repair_order/submit', _action_0)
    registry.add('PUT', '/api/repair_order/finish/<id>', _action_1)

