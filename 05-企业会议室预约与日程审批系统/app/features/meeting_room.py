"""会议室空间资源 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'meeting_room', 'label': '会议室空间资源', 'entity': 'meeting_room', 'desc': '字段：会议室名称、所在楼层、容纳人数、状态；查看可用会议室', 'business_rules': ['输入合法性校验通过后才执行「会议室空间资源」业务处理'], 'acceptance': ['字段：会议室名称、所在楼层、容纳人数、状态'], 'review_notes': [], 'fields': [{'name': 'name', 'label': '会议室名称', 'type': 'text', 'required': True}, {'name': 'floor', 'label': '所在楼层', 'type': 'text', 'required': True}, {'name': 'capacity', 'label': '容纳人数', 'type': 'number', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['可预约', '使用中', '维护中']}], 'actions': [{'key': 'action', 'label': '查看可用', 'method': 'GET', 'path': '/api/meeting_room/available', 'desc': '默认查询状态为可预约的空闲会议室，支持按名称或楼层筛选。', 'inputs': ['name', 'floor', 'status']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['name', 'floor']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['name', 'floor', 'capacity', 'status']}
    return db.put('meeting_room', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('meeting_room', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['name', 'floor', 'capacity', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('meeting_room', **cond) if cond else None


def _action_0(params, query, body):
    """GET /api/meeting_room/available — 查看可用"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    if source.get('id') not in (None, ''):
        row = db.first('meeting_room', id=source['id'])
        if not row:
            return {'ok': True, 'items': [], 'total': 0, 'message': '未找到目标记录'}
        return {'ok': True, 'item': row, 'items': [row], 'total': 1, 'message': '已查到记录 #%s' % row['id']}
    cond = {}
    for _k, _v in source.items():
        if _k in ['name', 'floor']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['name', 'floor', 'capacity', 'status']:
            cond[_k] = _v
    if 'status' not in cond and ('status' + '__contains') not in cond:
        cond['status'] = '可预约'
    rows = db.find('meeting_room', **cond) if cond else db.find('meeting_room')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    msg = ('当前共查到 %d 条可用记录' % len(rows)) if rows else '当前暂无可用记录'
    return {'ok': True, 'items': rows, 'total': len(rows), 'message': msg}


def register(registry):
    registry.add('GET', '/api/meeting_room/available', _action_0)

