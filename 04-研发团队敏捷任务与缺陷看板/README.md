# 研发团队敏捷任务与缺陷看板

> 由 ProCode Workflow 多智能体开发编排器生成。

## 启动

```bash
python main.py
```

默认 http://127.0.0.1:8080/ 。

## 功能

- **研发成员登录**：字段：账号、密码、部门；支持登录与注册
  - 动作 `登录校验`：POST `/api/user/login`
  - 动作 `注册用户`：POST `/api/user/register`
- **迭代任务看板**：字段：任务标题、负责人、优先级、状态；跟踪研发任务并标记完成
  - 动作 `标记完成`：PUT `/api/task/complete/<id>`
- **缺陷工单跟踪**：字段：缺陷标题、负责人、描述、紧急程度、状态；提交缺陷与关闭验收
  - 动作 `提交缺陷`：POST `/api/bug/report`
  - 动作 `关闭验收`：PUT `/api/bug/close/<id>`

## 测试

```bash
python -m unittest discover -s tests -v
```

## 架构

- `app/db.py` 按 DesignSpec 建表，提供通用 CRUD；
- `app/server.py` 提供 CRUD API 与静态页面；
- `app/features/<key>.py` 由大模型编写业务动作；
- `web/` 按 DesignSpec 的功能名分组展示：研发成员登录、迭代任务看板、缺陷工单跟踪。

## 边界

- 基础 CRUD 由框架提供，研发成员登录、迭代任务看板、缺陷工单跟踪 的业务规则由 feature 模块实现；
- 认证/权限等能力由 feature 动作实现，未做统一登录门禁。
