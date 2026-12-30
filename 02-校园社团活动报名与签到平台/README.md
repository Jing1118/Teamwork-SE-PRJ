# 校园社团活动报名与签到平台

> 由 ProCode Workflow 多智能体开发编排器生成。

## 启动

```bash
python main.py
```

默认 http://127.0.0.1:8080/ 。

## 功能

- **学生账号登录注册**：字段：学号、密码、角色；支持注册与登录
  - 动作 `登录校验`：POST `/api/user/login`
  - 动作 `注册用户`：POST `/api/user/register`
- **社团活动管理**：字段：活动标题、地点、开始时间、人数容量、状态；发布与管理活动
  - 动作 `发布活动`：POST `/api/activity/create`
  - 动作 `取消活动`：PUT `/api/activity/cancel/<id>`
- **活动报名记录**：字段：活动标题、申请人、报名日期、状态；管理报名记录
  - 动作 `提交报名`：POST `/api/registration/submit`
  - 动作 `取消报名`：PUT `/api/registration/cancel/<id>`
- **消息通知中心**：字段：通知标题、接收人、内容、状态；发送与标记已读
  - 动作 `标记已读`：PUT `/api/notice/read/<id>`

## 测试

```bash
python -m unittest discover -s tests -v
```

## 架构

- `app/db.py` 按 DesignSpec 建表，提供通用 CRUD；
- `app/server.py` 提供 CRUD API 与静态页面；
- `app/features/<key>.py` 由大模型编写业务动作；
- `web/` 按 DesignSpec 的功能名分组展示：学生账号登录注册、社团活动管理、活动报名记录、消息通知中心。

## 边界

- 基础 CRUD 由框架提供，学生账号登录注册、社团活动管理、活动报名记录、消息通知中心 的业务规则由 feature 模块实现；
- 认证/权限等能力由 feature 动作实现，未做统一登录门禁。
