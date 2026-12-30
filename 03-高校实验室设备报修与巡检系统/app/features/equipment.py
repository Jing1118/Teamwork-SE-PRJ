"""实验设备台账 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'equipment', 'label': '实验设备台账', 'entity': 'equipment', 'desc': '字段：设备名称、编号、所属实验室、状态；按需求免登录直达查询设备', 'business_rules': ['输入合法性校验通过后才执行「实验设备台账」业务处理'], 'acceptance': ['字段：设备名称、编号、所属实验室、状态'], 'review_notes': [], 'fields': [{'name': 'device_name', 'label': '设备名称', 'type': 'text', 'required': True}, {'name': 'asset_code', 'label': '编号', 'type': 'text', 'required': True}, {'name': 'lab_name', 'label': '所属实验室', 'type': 'text', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['正常运行', '待维修', '已报废']}], 'actions': [{'key': 'action', 'label': '查询设备', 'method': 'GET', 'path': '/api/equipment/search', 'desc': '按设备名称、编号或所属实验室快速模糊查询台账。', 'inputs': ['device_name', 'asset_code', 'lab_name']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['device_name', 'asset_code']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['device_name', 'asset_code', 'lab_name', 'status']}
    return db.put('equipment', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('equipment', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['device_name', 'asset_code', 'lab_name', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('equipment', **cond) if cond else None


def _action_0(params, query, body):
    """GET /api/equipment/search — 查询设备"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    if source.get('id') not in (None, ''):
        row = db.first('equipment', id=source['id'])
        if not row:
            return {'ok': True, 'items': [], 'total': 0, 'message': '未找到目标记录'}
        return {'ok': True, 'item': row, 'items': [row], 'total': 1, 'message': '已查到记录 #%s' % row['id']}
    cond = {}
    for _k, _v in source.items():
        if _k in ['device_name', 'asset_code', 'lab_name']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['device_name', 'asset_code', 'lab_name', 'status']:
            cond[_k] = _v
    rows = db.find('equipment', **cond) if cond else db.find('equipment')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    msg = ('共查到 %d 条匹配记录' % len(rows)) if rows else '未查到匹配记录'
    return {'ok': True, 'items': rows, 'total': len(rows), 'message': msg}


def register(registry):
    registry.add('GET', '/api/equipment/search', _action_0)

