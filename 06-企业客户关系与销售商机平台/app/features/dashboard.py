"""运营业绩看板 — 兜底模块（模型输出不可用，使用规则生成的可用实现）。"""
import hashlib
import json
from app import db
from app.registry import Response

META = {'key': 'dashboard', 'label': '运营业绩看板', 'entity': 'dashboard', 'desc': '字段：指标名称、数值、分类、状态；查看业绩统计汇总', 'business_rules': ['输入合法性校验通过后才执行「运营业绩看板」业务处理'], 'acceptance': ['字段：指标名称、数值、分类、状态'], 'review_notes': [], 'fields': [{'name': 'name', 'label': '指标名称', 'type': 'text', 'required': True}, {'name': 'metric_value', 'label': '数值', 'type': 'number', 'required': True}, {'name': 'category', 'label': '分类', 'type': 'text', 'required': False}, {'name': 'status', 'label': '状态', 'type': 'select', 'required': False, 'options': ['进行中', '已达标', '需关注']}], 'actions': [{'key': 'action', 'label': '统计汇总', 'method': 'GET', 'path': '/api/dashboard/summary', 'desc': '按状态分组汇总数量并统计数值指标，返回可核验的统计结果。', 'inputs': ['name', 'metric_value', 'category']}]}


def _err(msg, code=400):
    return Response(json.dumps({'ok': False, 'error': msg}, ensure_ascii=False), status=code)


def _required_error(source):
    for name in ['name', 'metric_value']:
        if not source.get(name):
            return '缺少必填字段：%s' % name
    return None


def _persist(body):
    row = {k: v for k, v in (body or {}).items() if k in ['name', 'metric_value', 'category', 'status']}
    return db.put('dashboard', row)


def _match_row(source):
    src = source or {}
    rid = src.get('id')
    if rid not in (None, ''):
        row = db.first('dashboard', id=rid)
        if row:
            return row
    cond = {k: v for k, v in src.items() if k in ['name', 'metric_value', 'category', 'status'] and v not in (None, '') and k != 'id'}
    return db.first('dashboard', **cond) if cond else None


def _action_0(params, query, body):
    """GET /api/dashboard/summary — 统计汇总"""
    source = {}
    if isinstance(body, dict):
        source.update({k: v for k, v in body.items() if v not in (None, '')})
    if isinstance(query, dict):
        source.update({k: v for k, v in query.items() if v not in (None, '')})
    if isinstance(params, dict):
        source.update({k: v for k, v in params.items() if v not in (None, '')})
    cond = {}
    for _k, _v in source.items():
        if _k in ['name', 'category']:
            cond[_k + '__contains'] = str(_v).strip()
        elif _k in ['name', 'metric_value', 'category', 'status']:
            cond[_k] = _v
    rows = db.find('dashboard', **cond) if cond else db.find('dashboard')
    kw = str(source.get('keyword') or source.get('q') or '').strip().lower()
    if kw:
        rows = [r for r in rows if kw in json.dumps(r, ensure_ascii=False).lower()]
    by_status = {o: 0 for o in ['进行中', '已达标', '需关注']}
    for _r in rows:
        _sv = str(_r.get('status') or '未设置')
        by_status[_sv] = by_status.get(_sv, 0) + 1
    metrics = {}
    _vals = [float(_r['metric_value']) for _r in rows if _r.get('metric_value') not in (None, '')]
    if _vals:
        metrics['metric_value'] = {'label': '数值', 'sum': round(sum(_vals), 2), 'avg': round(sum(_vals) / len(_vals), 2)}
    parts = ['共统计 %d 条记录' % len(rows)]
    if by_status:
        parts.append('状态分布：' + '、'.join('%s %d' % (k, v) for k, v in by_status.items()))
    for _m in metrics.values():
        parts.append('%s合计 %s（均值 %s）' % (_m['label'], _m['sum'], _m['avg']))
    return {'ok': True, 'items': rows, 'total': len(rows), 'summary': {'total': len(rows), 'by_status': by_status, 'metrics': metrics}, 'message': '｜'.join(parts)}


def register(registry):
    registry.add('GET', '/api/dashboard/summary', _action_0)

