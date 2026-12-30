"""销售商机订单 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'order', 'label': '销售商机订单', 'entity': 'order', 'desc': '字段：订单标题、客户名称、金额、状态；跟踪成交与回款进度', 'business_rules': ['输入合法性校验通过后才执行「销售商机订单」业务处理'], 'acceptance': ['字段：订单标题、客户名称、金额、状态'], 'review_notes': [], 'fields': [{'name': 'title', 'label': '订单标题', 'type': 'text', 'required': True}, {'name': 'name', 'label': '客户名称', 'type': 'text', 'required': True}, {'name': 'amount', 'label': '金额', 'type': 'number', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['待跟进', '报价中', '已签约', '已流失']}], 'actions': [{'key': 'action', 'label': '新建商机订单', 'method': 'POST', 'path': '/api/order/create', 'desc': '录入销售商机订单并默认置为待跟进。', 'inputs': ['title', 'name', 'amount', 'status']}, {'key': 'action', 'label': '确认签约成交', 'method': 'PUT', 'path': '/api/order/win/<id>', 'desc': '将指定商机订单状态流转为已签约。', 'inputs': []}, {'key': 'action', 'label': '查询商机订单', 'method': 'GET', 'path': '/api/order/mine', 'desc': '按订单标题、客户名称或状态检索商机订单。', 'inputs': ['title', 'name', 'status']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['title', 'name']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'name', 'amount', 'status']}
    return db.put('order', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('order', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['title', 'name', 'amount', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('order', **cond) if cond else None


def _action_0(params, query, body):
    """POST /api/order/create — 新建商机订单"""
    err = _required_error(body)
    if err:
        return _err(err)
    row = {k: v for k, v in (body or {}).items() if k in ['title', 'name', 'amount', 'status'] and v not in (None, '')}
    if not row.get('status'):
        row['status'] = '待跟进'
    exists = db.first('order', **row) if row else None
    if exists:
        return {'ok': True, 'id': exists['id'], 'item': exists, 'created': False, 'message': '记录已存在，未重复提交', 'action': 'action'}
    try:
        rid = _persist(row)
    except Exception as exc:
        return _err('写入失败：%s' % exc, 500)
    return {'ok': True, 'id': rid, 'item': db.first('order', id=rid), 'created': True, 'message': '新建商机订单成功', 'action': 'action'}


def _action_1(params, query, body):
    """PUT /api/order/win/<id> — 确认签约成交"""
    source = dict(body or {})
    source.update({k: v for k, v in (query or {}).items() if v not in (None, '')})
    source.update({k: v for k, v in (params or {}).items() if v not in (None, '')})
    row = _match_row(source)
    if not row:
        return _err('未找到可修改的记录，请先新增或指定目标记录 ID')
    patch = {k: v for k, v in (body or {}).items() if k in ['title', 'name', 'amount', 'status'] and k != 'id' and v not in (None, '')}
    for _k, _v in {'status': '已签约'}.items():
        patch[_k] = _v
    db.put('order', patch, id=row['id'])
    updated = db.first('order', id=row['id'])
    return {'ok': True, 'id': row['id'], 'item': updated, 'message': '确认签约成交成功（当前状态：已签约）', 'action': 'action'}


def _action_2(params, query, body):
    """GET /api/order/mine — 查询商机订单"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    if source.get('id') not in (None, ''):
        row = db.first('order', id=source['id'])
        if not row:
            return {'ok': True, 'items': [], 'total': 0, 'message': '未找到目标记录'}
        return {'ok': True, 'item': row, 'items': [row], 'total': 1, 'message': '已查到记录 #%s' % row['id']}
    cond = {}
    for _k, _v in source.items():
        if _k in ['title', 'name']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['title', 'name', 'amount', 'status']:
            cond[_k] = _v
    rows = db.find('order', **cond) if cond else db.find('order')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    msg = ('共查到 %d 条匹配记录' % len(rows)) if rows else '未查到匹配记录'
    return {'ok': True, 'items': rows, 'total': len(rows), 'message': msg}


def register(registry):
    registry.add('POST', '/api/order/create', _action_0)
    registry.add('PUT', '/api/order/win/<id>', _action_1)
    registry.add('GET', '/api/order/mine', _action_2)

