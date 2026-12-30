# 企业客户关系与销售商机平台

> 由 ProCode Workflow 多智能体开发编排器生成。

## 启动

```bash
python main.py
```

默认 http://127.0.0.1:8080/ 。

## 功能

- **客户档案管理**：字段：客户名称、联系人、行业分类、状态；无需登录直接管理企业客户
  - 动作 `检索客户`：GET `/api/customer/search`
- **销售商机订单**：字段：订单标题、客户名称、金额、状态；跟踪成交与回款进度
  - 动作 `新建商机订单`：POST `/api/order/create`
  - 动作 `确认签约成交`：PUT `/api/order/win/<id>`
  - 动作 `查询商机订单`：GET `/api/order/mine`
- **运营业绩看板**：字段：指标名称、数值、分类、状态；查看业绩统计汇总
  - 动作 `统计汇总`：GET `/api/dashboard/summary`

## 测试

```bash
python -m unittest discover -s tests -v
```

## 架构

- `app/db.py` 按 DesignSpec 建表，提供通用 CRUD；
- `app/server.py` 提供 CRUD API 与静态页面；
- `app/features/<key>.py` 由大模型编写业务动作；
- `web/` 按 DesignSpec 的功能名分组展示：客户档案管理、销售商机订单、运营业绩看板。

## 边界

- 基础 CRUD 由框架提供，客户档案管理、销售商机订单、运营业绩看板 的业务规则由 feature 模块实现；
- 认证/权限等能力由 feature 动作实现，未做统一登录门禁。
