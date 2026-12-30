# 校园二手书交易与借阅平台

> 由 ProCode Workflow 多智能体开发编排器生成。

## 启动

```bash
python main.py
```

默认 http://127.0.0.1:8080/ 。

## 功能

- **用户登录与注册**：字段：学号、密码、角色；支持登录与新用户注册
  - 动作 `登录校验`：POST `/api/user/login`
  - 动作 `注册用户`：POST `/api/user/register`
- **精选图书馆藏**：字段：书名、作者、分类、库存数量、状态；支持馆藏检索与详情查询
  - 动作 `查询图书详情`：GET `/api/book/detail`
  - 动作 `搜索图书`：GET `/api/book/search`
- **借阅与归还管理**：字段：借阅人、书名、应还日期、状态；支持借阅登记与归还
  - 动作 `借阅图书`：POST `/api/borrow/borrow`
  - 动作 `归还图书`：PUT `/api/borrow/return/<id>`
- **二手书交易订单**：字段：订单标题、买家、金额、状态；支持下单与查询订单
  - 动作 `提交买书订单`：POST `/api/order/purchase`
  - 动作 `查询我的订单`：GET `/api/order/mine`

## 测试

```bash
python -m unittest discover -s tests -v
```

## 架构

- `app/db.py` 按 DesignSpec 建表，提供通用 CRUD；
- `app/server.py` 提供 CRUD API 与静态页面；
- `app/features/<key>.py` 由大模型编写业务动作；
- `web/` 按 DesignSpec 的功能名分组展示：用户登录与注册、精选图书馆藏、借阅与归还管理、二手书交易订单。

## 边界

- 基础 CRUD 由框架提供，用户登录与注册、精选图书馆藏、借阅与归还管理、二手书交易订单 的业务规则由 feature 模块实现；
- 认证/权限等能力由 feature 动作实现，未做统一登录门禁。
