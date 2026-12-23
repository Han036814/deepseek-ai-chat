# DeepSeek AI 聊天应用 — 规格设计文档（SPEC）

> 版本：v1.0 ｜ 日期：2026-12-23 ｜ 状态：已评审

## 1. 项目概述

### 1.1 项目目标

构建一个基于 **DeepSeek API** 的全栈 AI 聊天应用，用户可以在网页上与 AI 助手进行流式对话，并持久化管理多个会话及其历史消息。

### 1.2 核心功能

| 编号 | 功能 | 说明 |
|------|------|------|
| F1 | 会话管理 | 新建、查看、删除会话；会话标题自动取首条消息前 20 字 |
| F2 | 流式聊天 | 用户发送消息，AI 回复以 SSE（Server-Sent Events）方式逐 token 流式返回并实时渲染 |
| F3 | 历史持久化 | 用户消息与 AI 回复均存入 MySQL，刷新页面后可恢复完整历史 |
| F4 | 多会话切换 | 侧边栏会话列表，点击切换，各会话消息相互隔离 |
| F5 | 错误处理 | API Key 未配置、网络错误、数据库错误等均返回明确错误信息，前端可感知 |

### 1.3 用户角色

单用户应用，无登录注册体系。

## 2. 技术选型

| 层 | 技术 | 版本 | 选型理由 |
|----|------|------|----------|
| 前端 | React + Vite | React 18 / Vite 5 | 组件化开发，Vite 冷启动快、HMR 体验好 |
| 前端样式 | 原生 CSS | — | 零额外依赖，保持轻量 |
| 后端 | FastAPI + Uvicorn | FastAPI 0.115+ / Python 3.13 | 异步支持好、自动 OpenAPI 文档、类型安全 |
| ORM | SQLAlchemy 2.0 + PyMySQL | — | 成熟稳定的 MySQL 访问层 |
| HTTP 客户端 | httpx | — | 支持异步与流式响应，用于代理 DeepSeek API |
| 数据库 | MySQL | 8.0 | 关系型存储会话与消息 |
| 容器化 | Docker + Docker Compose | — | 前端、后端、数据库三容器编排 |
| Web 服务器 | Nginx | alpine | 前端容器内托管静态资源并反向代理 `/api` 到后端 |

## 3. 系统架构

### 3.1 部署架构（Docker Compose）

```
┌────────────┐   HTTP    ┌─────────────────────┐        ┌─────────────┐
│  浏览器     │ ────────► │ frontend 容器        │        │ backend 容器 │
│ localhost  │   :8080   │ Nginx :80            │ ─────► │ Uvicorn :8000│
│            │           │  ├─ 静态资源(dist)    │  /api  │  FastAPI     │
└────────────┘           │  └─ /api 反向代理     │        └──────┬──────┘
                         └─────────────────────┘               │
                                                   ┌───────────┴───────────┐
                                                   ▼                       ▼
                                            ┌─────────────┐      ┌──────────────────┐
                                            │ db 容器      │      │ DeepSeek API      │
                                            │ MySQL 8 :3306│      │ （外部服务）       │
                                            └─────────────┘      └──────────────────┘
```

- 三个容器组成同一 bridge 网络 `app-net`，通过服务名互相访问（`backend`、`db`）。
- 浏览器只访问 frontend 容器的 8080 端口；`/api/*` 由 Nginx 转发至 `backend:8000`，无跨域问题。
- backend 通过 `https://api.deepseek.com` 调用大模型（需容器可访问外网）。

### 3.2 后端分层

```
backend/
├── app/
│   ├── main.py          # FastAPI 入口：CORS、路由注册、启动建表、/api/health
│   ├── config.py        # pydantic-settings 读取环境变量
│   ├── database.py      # SQLAlchemy engine / SessionLocal / get_db 依赖
│   ├── models.py        # Conversation、Message ORM 模型
│   ├── schemas.py       # Pydantic 请求/响应模型
│   └── routers/
│       ├── conversations.py  # 会话 CRUD
│       └── chat.py           # 流式聊天（SSE 代理 DeepSeek）
├── requirements.txt
└── Dockerfile
```

## 4. 数据库设计

数据库名：`deepseek_chat`，字符集 `utf8mb4`。

### 4.1 conversations（会话表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INT | PK, AUTO_INCREMENT | 会话 ID |
| title | VARCHAR(200) | NOT NULL, 默认"新会话" | 会话标题 |
| created_at | DATETIME | NOT NULL | 创建时间 |
| updated_at | DATETIME | NOT NULL | 最近活跃时间（每次对话更新） |

### 4.2 messages（消息表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INT | PK, AUTO_INCREMENT | 消息 ID |
| conversation_id | INT | FK → conversations.id, ON DELETE CASCADE, NOT NULL, INDEX | 所属会话 |
| role | VARCHAR(16) | NOT NULL | `user` / `assistant` |
| content | TEXT | NOT NULL | 消息内容 |
| created_at | DATETIME | NOT NULL | 创建时间 |

> 删除会话时级联删除其所有消息。应用启动时通过 `Base.metadata.create_all` 自动建表（开发/演示场景；生产应使用迁移工具）。

### 4.3 ER 关系

```
conversations 1 ──── * messages
```

## 5. API 接口规格

统一前缀 `/api`。所有错误响应格式：`{"detail": "错误描述"}`。

### 5.1 健康检查

`GET /api/health` → `200 {"status": "ok"}`

### 5.2 会话列表

`GET /api/conversations`

```json
200 [
  {"id": 1, "title": "你好，请介绍一下自己", "created_at": "2026-12-23T10:00:00", "updated_at": "2026-12-23T10:05:00", "message_count": 4}
]
```

按 `updated_at` 倒序排列。

### 5.3 创建会话

`POST /api/conversations`，Body 可选 `{"title": "自定义标题"}`

```json
201 {"id": 2, "title": "新会话", "created_at": "...", "updated_at": "...", "message_count": 0}
```

### 5.4 删除会话

`DELETE /api/conversations/{id}` → `204`（级联删除消息）；会话不存在 → `404`

### 5.5 会话消息

`GET /api/conversations/{id}/messages`

```json
200 [
  {"id": 1, "role": "user", "content": "你好", "created_at": "..."},
  {"id": 2, "role": "assistant", "content": "你好！有什么可以帮您？", "created_at": "..."}
]
```

按 `id` 升序。

### 5.6 流式聊天（核心接口）

`POST /api/conversations/{id}/chat`

请求：

```json
{"message": "什么是 gitflow？"}
```

响应：`Content-Type: text/event-stream`，SSE 事件流：

```
data: {"token": "Git"}

data: {"token": "flow"}

data: {"token": " 是..."}

data: [DONE]
```

处理流程：

1. 校验会话存在（不存在 → SSE 内返回 `data: {"error": "会话不存在"}` 后结束）；
2. 保存用户消息入库，更新会话 `updated_at`；若标题仍为默认值，用本条消息前 20 字生成标题；
3. 读取该会话全部历史消息，转换为 DeepSeek `messages` 数组（role/content 映射），调用 `POST https://api.deepseek.com/chat/completions`（`model: deepseek-chat`，`stream: true`，携带 `Authorization: Bearer $DEEPSEEK_API_KEY`）；
4. 逐块透传 token（`{"token": "..."}`），同时累积完整回复；
5. 流结束后将 assistant 完整回复入库，发送 `data: [DONE]`；
6. DeepSeek 调用失败（含 API Key 未配置）→ 发送 `data: {"error": "..."}` 并回滚：删除刚存入的用户消息，避免产生悬空数据。

## 6. 前端设计

### 6.1 页面布局

单页应用，两栏布局：

```
┌──────────────┬──────────────────────────────┐
│  侧边栏       │  聊天主区                      │
│ ┌──────────┐ │ ┌──────────────────────────┐ │
│ │ + 新会话  │ │ │  消息列表                  │ │
│ ├──────────┤ │ │  [用户气泡-右]            │ │
│ │ 会话1    │ │ │  [AI气泡-左, 流式渲染]      │ │
│ │ 会话2    │ │ │                          │ │
│ │ (悬停删除)│ │ ├──────────────────────────┤ │
│ └──────────┘ │ │ [输入框........] [发送]   │ │
│              │ └──────────────────────────┘ │
└──────────────┴──────────────────────────────┘
```

### 6.2 组件划分

| 组件 | 职责 |
|------|------|
| `App` | 全局状态（会话列表、当前会话、消息列表）、API 调用、流式读取 |
| `Sidebar` | 新会话按钮 + 会话列表容器 |
| `ConversationItem` | 单个会话项：标题、选中态、删除按钮 |
| `ChatWindow` | 消息区 + 输入区容器，负责滚动到底部 |
| `MessageBubble` | 单条消息气泡，区分 user/assistant 样式 |
| `InputBar` | 输入框 + 发送按钮，Enter 发送、Shift+Enter 换行，发送中禁用 |

### 6.3 关键交互逻辑

- **发送消息**：若无当前会话先自动创建 → 乐观插入用户气泡 → `fetch` POST chat 接口 → 读取 `response.body.getReader()` 解析 SSE → 逐 token 追加到 AI 气泡 → `[DONE]` 后刷新会话列表（标题/排序可能变化）。
- **流式期间**：发送按钮禁用并显示"生成中…"，AI 气泡末尾显示光标动画。
- **错误**：SSE 中收到 `{"error": ...}` 或 HTTP 非 2xx → 在消息区显示错误提示条。

### 6.4 开发环境代理

Vite dev server 配置 proxy：`/api` → `http://localhost:8000`，与生产环境 Nginx 转发行为一致，前端代码统一使用相对路径 `/api/...`。

## 7. 配置项与环境变量

### 7.1 后端（`.env`，不入库，提供 `.env.example` 模板）

| 变量 | 示例值 | 说明 |
|------|--------|------|
| `DEEPSEEK_API_KEY` | `sk-...` | DeepSeek 平台 API Key（必填） |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API 基地址，可覆盖 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 模型名 |
| `DATABASE_URL` | `mysql+pymysql://root:root123@db:3306/deepseek_chat` | 容器内指向服务名 `db`；本地开发指向 `localhost` |

### 7.2 Docker Compose（`.env`）

| 变量 | 说明 |
|------|------|
| `MYSQL_ROOT_PASSWORD` | MySQL root 密码 |
| `DEEPSEEK_API_KEY` | 注入 backend 容器 |
| `FRONTEND_PORT` | 前端对外端口，默认 `8080` |

## 8. 容器化设计

### 8.1 frontend/Dockerfile（多阶段构建）

1. **build 阶段**：`node:20-alpine`，`npm ci` → `npm run build` 产出 `dist/`；
2. **运行阶段**：`nginx:alpine`，拷贝 `dist/` 至 `/usr/share/nginx/html`，拷贝自定义 `nginx.conf`（含 `/api` 反向代理至 `backend:8000`），暴露 80。

### 8.2 backend/Dockerfile

`python:3.13-slim` 基础镜像，安装 `requirements.txt`，拷贝代码，`CMD uvicorn app.main:app --host 0.0.0.0 --port 8000`。

### 8.3 docker-compose.yml 编排

| 服务 | 镜像/构建 | 端口 | 依赖 | 健康检查 |
|------|-----------|------|------|----------|
| `db` | `mysql:8.0` | 3306（仅内部网络） | — | `mysqladmin ping` |
| `backend` | `./backend` | 8000（仅内部网络） | `db: condition: service_healthy` | `GET /api/health` |
| `frontend` | `./frontend` | `${FRONTEND_PORT}:80` | `backend: service_started` | — |

- 统一网络 `app-net`；MySQL 数据通过具名卷 `mysql-data` 持久化。
- 启动命令：`docker compose up -d --build`，访问 `http://localhost:8080`。

## 9. 目录结构（最终交付形态）

```
Deepseek/
├── docs/                    # 规格与计划文档（本文件所在）
│   ├── SPEC.md
│   └── PLAN.md
├── frontend/                # React 前端
│   ├── src/
│   ├── Dockerfile
│   ├── nginx.conf
│   └── package.json
├── backend/                 # FastAPI 后端
│   ├── app/
│   ├── requirements.txt
│   ├── Dockerfile
│   └── .env.example
├── docker-compose.yml
├── .env.example             # compose 变量模板
├── .gitignore
└── README.md
```

## 10. 非功能性要求

- **安全**：`.env`（含密钥）绝不提交入库；MySQL 不向宿主机暴露端口（仅 compose 内部网络访问）。
- **健壮性**：数据库连接失败、DeepSeek 超时（httpx timeout 60s）均有错误提示；流式中断不留脏数据。
- **可观测**：`/api/health` 供容器健康检查与部署验证。
- **兼容性**：Chrome / Edge 现代版本。