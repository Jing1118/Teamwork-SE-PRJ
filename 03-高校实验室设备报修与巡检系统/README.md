# 高校实验室设备报修与巡检系统

> 由 ProCode Workflow 多智能体开发编排器生成。

## 启动

```bash
python main.py
```

默认 http://127.0.0.1:8080/ 。

## 功能

- **故障报修工单**：字段：故障设备、报修人、故障描述、紧急程度、状态；提交报修与完工验收
  - 动作 `提交报修`：POST `/api/repair_order/submit`
  - 动作 `完工验收`：PUT `/api/repair_order/finish/<id>`
- **实验设备台账**：字段：设备名称、编号、所属实验室、状态；按需求免登录直达查询设备
  - 动作 `查询设备`：GET `/api/equipment/search`
- **例行安全巡检**：字段：实验室、巡检人、巡检日期、状态；提交巡检结论
  - 动作 `提交巡检`：POST `/api/inspection/record`
  - 动作 `标记已整改`：PUT `/api/inspection/rectify/<id>`

## 测试

```bash
python -m unittest discover -s tests -v
```

## 架构

- `app/db.py` 按 DesignSpec 建表，提供通用 CRUD；
- `app/server.py` 提供 CRUD API 与静态页面；
- `app/features/<key>.py` 由大模型编写业务动作；
- `web/` 按 DesignSpec 的功能名分组展示：故障报修工单、实验设备台账、例行安全巡检。

## 边界

- 基础 CRUD 由框架提供，故障报修工单、实验设备台账、例行安全巡检 的业务规则由 feature 模块实现；
- 认证/权限等能力由 feature 动作实现，未做统一登录门禁。
