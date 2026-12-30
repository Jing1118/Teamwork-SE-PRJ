# 企业会议室预约与日程审批系统

> 由 ProCode Workflow 多智能体开发编排器生成。

## 启动

```bash
python main.py
```

默认 http://127.0.0.1:8080/ 。

## 功能

- **员工账号登录**：字段：员工号、密码、部门；支持员工登录与注册
  - 动作 `登录校验`：POST `/api/user/login`
  - 动作 `注册用户`：POST `/api/user/register`
- **会议室空间资源**：字段：会议室名称、所在楼层、容纳人数、状态；查看可用会议室
  - 动作 `查看可用`：GET `/api/meeting_room/available`
- **会议预约申请**：字段：会议室、申请人、会议主题、开始时间、状态；发起预约与取消预约
  - 动作 `发起预约`：POST `/api/booking/reserve`
  - 动作 `取消预约`：PUT `/api/booking/cancel/<id>`
- **日程审批流转**：字段：会议主题、审批人、备注、状态；审批通过预约
  - 动作 `审批通过`：PUT `/api/approval/approve/<id>`

## 测试

```bash
python -m unittest discover -s tests -v
```

## 架构

- `app/db.py` 按 DesignSpec 建表，提供通用 CRUD；
- `app/server.py` 提供 CRUD API 与静态页面；
- `app/features/<key>.py` 由大模型编写业务动作；
- `web/` 按 DesignSpec 的功能名分组展示：员工账号登录、会议室空间资源、会议预约申请、日程审批流转。

## 边界

- 基础 CRUD 由框架提供，员工账号登录、会议室空间资源、会议预约申请、日程审批流转 的业务规则由 feature 模块实现；
- 认证/权限等能力由 feature 动作实现，未做统一登录门禁。
