"""精选图书馆藏 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'book', 'label': '精选图书馆藏', 'entity': 'book', 'desc': '字段：书名、作者、分类、库存数量、状态；支持馆藏检索与详情查询', 'business_rules': ['输入合法性校验通过后才执行「精选图书馆藏」业务处理'], 'acceptance': ['字段：书名、作者、分类、库存数量、状态'], 'review_notes': [], 'fields': [{'name': 'book_title', 'label': '书名', 'type': 'text', 'required': True}, {'name': 'author', 'label': '作者', 'type': 'text', 'required': True}, {'name': 'category', 'label': '分类', 'type': 'text', 'required': False}, {'name': 'quantity', 'label': '库存数量', 'type': 'number', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['可借阅', '已借出', '已下架']}], 'actions': [{'key': 'action', 'label': '查询图书详情', 'method': 'GET', 'path': '/api/book/detail', 'desc': '按书名或 ID 查询单条图书详情，查询不到要明确返回。', 'inputs': ['book_title', 'author', 'category']}, {'key': 'action', 'label': '搜索图书', 'method': 'GET', 'path': '/api/book/search', 'desc': '按关键词在书名/作者/分类中模糊检索，返回匹配列表。', 'inputs': ['book_title', 'author', 'category']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['book_title', 'author']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['book_title', 'author', 'category', 'quantity', 'status']}
    return db.put('book', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('book', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['book_title', 'author', 'category', 'quantity', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('book', **cond) if cond else None


def _action_0(params, query, body):
    """GET /api/book/detail — 查询图书详情"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    if source.get('id') not in (None, ''):
        row = db.first('book', id=source['id'])
        if not row:
            return {'ok': True, 'items': [], 'total': 0, 'message': '未找到目标记录'}
        return {'ok': True, 'item': row, 'items': [row], 'total': 1, 'message': '已查到记录 #%s' % row['id']}
    cond = {}
    for _k, _v in source.items():
        if _k in ['book_title', 'author', 'category']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['book_title', 'author', 'category', 'quantity', 'status']:
            cond[_k] = _v
    rows = db.find('book', **cond) if cond else db.find('book')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    msg = ('共查到 %d 条匹配记录' % len(rows)) if rows else '未查到匹配记录'
    return {'ok': True, 'items': rows, 'total': len(rows), 'message': msg}


def _action_1(params, query, body):
    """GET /api/book/search — 搜索图书"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    if source.get('id') not in (None, ''):
        row = db.first('book', id=source['id'])
        if not row:
            return {'ok': True, 'items': [], 'total': 0, 'message': '未找到目标记录'}
        return {'ok': True, 'item': row, 'items': [row], 'total': 1, 'message': '已查到记录 #%s' % row['id']}
    cond = {}
    for _k, _v in source.items():
        if _k in ['book_title', 'author', 'category']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['book_title', 'author', 'category', 'quantity', 'status']:
            cond[_k] = _v
    rows = db.find('book', **cond) if cond else db.find('book')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    msg = ('共查到 %d 条匹配记录' % len(rows)) if rows else '未查到匹配记录'
    return {'ok': True, 'items': rows, 'total': len(rows), 'message': msg}


def register(registry):
    registry.add('GET', '/api/book/detail', _action_0)
    registry.add('GET', '/api/book/search', _action_1)

