"""客户档案管理 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'customer', 'label': '客户档案管理', 'entity': 'customer', 'desc': '字段：客户名称、联系人、行业分类、状态；无需登录直接管理企业客户', 'business_rules': ['输入合法性校验通过后才执行「客户档案管理」业务处理'], 'acceptance': ['字段：客户名称、联系人、行业分类、状态'], 'review_notes': [], 'fields': [{'name': 'name', 'label': '客户名称', 'type': 'text', 'required': True}, {'name': 'contact', 'label': '联系人', 'type': 'text', 'required': True}, {'name': 'category', 'label': '行业分类', 'type': 'text', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['潜在客户', '跟进中', '已签约', '已流失']}], 'actions': [{'key': 'action', 'label': '检索客户', 'method': 'GET', 'path': '/api/customer/search', 'desc': '按客户名称、行业或状态模糊检索客户档案。', 'inputs': ['name', 'category', 'status']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['name', 'contact']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['name', 'contact', 'category', 'status']}
    return db.put('customer', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('customer', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['name', 'contact', 'category', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('customer', **cond) if cond else None


def _action_0(params, query, body):
    """GET /api/customer/search — 检索客户"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    if source.get('id') not in (None, ''):
        row = db.first('customer', id=source['id'])
        if not row:
            return {'ok': True, 'items': [], 'total': 0, 'message': '未找到目标记录'}
        return {'ok': True, 'item': row, 'items': [row], 'total': 1, 'message': '已查到记录 #%s' % row['id']}
    cond = {}
    for _k, _v in source.items():
        if _k in ['name', 'contact', 'category']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['name', 'contact', 'category', 'status']:
            cond[_k] = _v
    rows = db.find('customer', **cond) if cond else db.find('customer')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    msg = ('共查到 %d 条匹配记录' % len(rows)) if rows else '未查到匹配记录'
    return {'ok': True, 'items': rows, 'total': len(rows), 'message': msg}


def register(registry):
    registry.add('GET', '/api/customer/search', _action_0)

