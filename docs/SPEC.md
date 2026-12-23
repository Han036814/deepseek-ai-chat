# DeepSeek AI 聊天应用 — 规格设计文档（SPEC）

> 版本：v2.1 ｜ 日期：2026-12-23 ｜ 状态：已评审
> v2.1 变更：LLM 服务商可配置切换（DeepSeek 官方 / 阿里云百炼等 OpenAI 兼容接口），逻辑模型名映射，新增 `GET /api/models`
> v2.0 变更：新增登录注册、Markdown 流式渲染、深度思考（R1）、联网搜索、模型切换、会话重命名

## 1. 项目概述

### 1.1 项目目标

构建一个基于 **DeepSeek API** 的全栈 AI 聊天应用：用户注册登录后与 AI 流式对话，支持 Markdown 渲染、深度思考过程展示、联网搜索、多模型切换，会话与消息按用户隔离并持久化到 MySQL，最终 Docker Compose 一键部署。

### 1.2 核心功能

| 编号 | 功能 | 说明 |
|------|------|------|
| F1 | 登录 / 注册 | 用户名+密码注册（bcrypt 哈希存储），JWT 登录态（有效期 7 天），未登录无法使用任何业务接口 |
| F2 | 会话管理 | 新建、查看、**重命名**、删除会话；标题默认取首条消息前 20 字；**数据按用户隔离** |
| F3 | 流式聊天 | 用户消息 → SSE 逐 token 流式返回，前端实时渲染 |
| F4 | Markdown 渲染 | AI 回复按 Markdown 渲染（标题/列表/代码块/表格/链接/引用等），流式过程中实时增量渲染 |
| F5 | 深度思考 | 选择 DeepSeek-R1 时，思考过程（reasoning_content）实时流式输出，前端以可折叠面板展示，随消息持久化，刷新后可回看 |
| F6 | 联网搜索 | 可开启联网搜索：后端经必应（Bing，国内可用、免 Key）检索 top5 结果注入模型上下文，前端显示「搜索中」状态与来源列表；搜索失败自动降级为普通对话 |
| F7 | 模型切换 | DeepSeek-V3（deepseek-chat，快速）/ DeepSeek-R1（deepseek-reasoner，深度思考）下拉切换，与「深度思考」开关双向联动 |
| F8 | 历史持久化 | 用户消息、AI 回复（含思考过程）均存 MySQL，刷新/重登后完整恢复 |
| F9 | 错误处理 | Key 未配置、网络错误、搜索失败、认证过期等均有明确提示，失败路径回滚脏数据 |

### 1.3 用户角色

多用户（注册制），无管理员角色。每个用户只能看到自己的会话。

## 2. 技术选型

| 层 | 技术 | 版本 | 选型理由 |
|----|------|------|----------|
| 前端 | React + Vite | React 18 / Vite 5 | 组件化、HMR 快 |
| Markdown 渲染 | react-markdown + remark-gfm | v9+ / v4+ | 流式增量渲染安全（默认不注入 HTML），GFM 支持表格/任务列表 |
| 后端 | FastAPI + Uvicorn | Python 3.13 | 异步、SSE 友好、自动 OpenAPI 文档 |
| 认证 | PyJWT + bcrypt | — | HS256 JWT；bcrypt 自适应成本加盐哈希（不用明文/MD5） |
| ORM | SQLAlchemy 2.0 + PyMySQL | — | 成熟稳定 |
| HTTP 客户端 | httpx | — | 异步流式，代理 DeepSeek |
| 联网搜索 | httpx + lxml 解析必应结果页 | — | **国内可用、免 API Key**；失败降级（生产建议换官方搜索 API） |
| 数据库 | MySQL | 8.0 | 关系型存储 |
| 容器化 | Docker + Docker Compose + Nginx | — | 三容器编排、静态托管与反向代理 |

## 3. 系统架构

### 3.1 部署架构（Docker Compose）

```
┌────────┐  HTTP :8080  ┌──────────────────┐         ┌──────────────────┐
│ 浏览器  │ ───────────► │ frontend 容器     │  /api   │ backend 容器      │
│        │              │ Nginx:80          │ ──────► │ Uvicorn:8000     │
└────────┘              │ 静态资源 + 反代    │         │  FastAPI + JWT   │
                        └──────────────────┘         └────┬────────┬────┘
                                                    ┌──────┘        └──────┐
                                                    ▼                      ▼
                                              ┌───────────┐    ┌────────────────────┐
                                              │ db 容器    │    │ 外部服务             │
                                              │ MySQL 8    │    │ DeepSeek API        │
                                              │ :3306      │    │ DuckDuckGo 搜索     │
                                              └───────────┘    └────────────────────┘
```

### 3.2 后端分层

```
backend/
├── app/
│   ├── main.py          # 入口：CORS、路由注册、启动建表、/api/health
│   ├── config.py        # pydantic-settings 环境变量
│   ├── database.py      # engine / SessionLocal / get_db
│   ├── models.py        # User、Conversation、Message ORM
│   ├── schemas.py       # Pydantic 模型
│   ├── deps.py          # get_current_user（JWT 认证依赖）
│   └── routers/
│       ├── auth.py          # 注册 / 登录 / 当前用户
│       ├── conversations.py # 会话 CRUD + 重命名（均按用户隔离）
│       └── chat.py          # SSE 流式聊天（模型切换/深度思考/联网搜索）
│   ├── search.py            # 联网搜索封装（必应结果页解析，15s 超时，失败降级）
├── tests/
│   └── smoke_test.py    # SQLite 内存级集成冒烟测试（认证/CRUD/重命名/聊天错误路径）
├── requirements.txt
└── Dockerfile
```

## 4. 数据库设计

数据库名 `deepseek_chat`，字符集 `utf8mb4`。

### 4.1 users（用户表）【v2.0 新增】

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INT | PK, AUTO_INCREMENT | 用户 ID |
| username | VARCHAR(50) | NOT NULL, **UNIQUE**, INDEX | 用户名（3–20 字符） |
| password_hash | VARCHAR(255) | NOT NULL | bcrypt 哈希（含盐，不可逆） |
| created_at | DATETIME | NOT NULL | 注册时间 |

### 4.2 conversations（会话表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INT | PK, AUTO_INCREMENT | 会话 ID |
| **user_id** | INT | FK → users.id, NOT NULL, INDEX【v2.0】 | 归属用户（数据隔离依据） |
| title | VARCHAR(200) | NOT NULL, 默认"新会话" | 标题（可重命名） |
| created_at / updated_at | DATETIME | NOT NULL | 创建 / 最近活跃时间 |

### 4.3 messages（消息表）

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INT | PK, AUTO_INCREMENT | 消息 ID |
| conversation_id | INT | FK → conversations.id, ON DELETE CASCADE, INDEX | 所属会话 |
| role | VARCHAR(16) | NOT NULL | `user` / `assistant` |
| content | TEXT | NOT NULL | 消息内容 |
| **reasoning** | TEXT | NULL【v2.0】 | R1 深度思考过程（仅 assistant 消息，普通模型为 NULL） |
| created_at | DATETIME | NOT NULL | 创建时间 |

> 启动时 `create_all` 自动建表。**注意**：v1.0 → v2.0 新增了列/表，已有旧库需删除数据卷重建（`docker compose down -v`）或手动 ALTER；全新部署无此问题。

### 4.4 ER 关系

```
users 1 ──── * conversations 1 ──── * messages
```

## 5. API 接口规格

统一前缀 `/api`。除 health/auth 外均需要请求头 `Authorization: Bearer <JWT>`；缺失或过期 → `401`。错误格式：`{"detail": "..."}`。

### 5.1 认证【v2.0 新增】

| 接口 | 请求 | 成功 | 失败 |
|------|------|------|------|
| `POST /api/auth/register` | `{"username":"zhangsan","password":"******"}` | `201 {"access_token","token_type":"bearer","user":{"id","username","created_at"}}` | 用户名已存在/格式不符 → `400` |
| `POST /api/auth/login` | 同上 | `200` 同 register | 用户名或密码错误 → `401` |
| `GET /api/auth/me` | Bearer Token | `200 {"id","username","created_at"}` | Token 无效 → `401` |

规则：用户名 3–20 字符；密码 6–72 字符（bcrypt 上限）；JWT HS256，payload `{sub: user_id, exp: now+7d}`，密钥来自环境变量 `JWT_SECRET`。

### 5.2 健康检查

`GET /api/health` → `200 {"status":"ok"}`（无需认证，供容器健康检查）

### 5.3 模型列表【v2.1 新增】

`GET /api/models`（无需认证）→

```json
[
  {"id": "deepseek-chat", "label": "qwen-plus（快速）"},
  {"id": "deepseek-reasoner", "label": "deepseek-v4.1-flash（深度思考）"}
]
```

前端模型下拉动态渲染；label 由后端配置生成（`MODEL_CHAT` / `MODEL_REASONER` 为服务商实际模型名），切换 LLM 服务商时前端零改动。

### 5.4 会话接口（均需认证，仅返回/操作本人会话）

| 接口 | 说明 | 响应 |
|------|------|------|
| `GET /api/conversations` | 本人会话列表（含消息数），按 updated_at 倒序 | `[{id,title,created_at,updated_at,message_count}]` |
| `POST /api/conversations` | 创建会话，body 可选 `{"title"}` | `201` 会话对象 |
| `PUT /api/conversations/{id}` | **重命名**【v2.0】，body `{"title":"新标题"}`（1–200 字符） | 更新后会话对象；非本人 → `404` |
| `DELETE /api/conversations/{id}` | 删除会话（级联删消息） | `204`；非本人/不存在 → `404` |
| `GET /api/conversations/{id}/messages` | 消息列表（正序） | `[{id,role,content,reasoning,created_at}]` |

### 5.5 流式聊天（核心接口，v2.0 升级）

`POST /api/conversations/{id}/chat`（需认证，仅会话属主）

请求：

```json
{
  "message": "什么是 gitflow？",
  "model": "deepseek-chat",        // 逻辑模型名：deepseek-chat | deepseek-reasoner，非法值 → 400
                                    // 后端按 MODEL_CHAT/MODEL_REASONER 映射为服务商实际模型名【v2.1】
  "web_search": false              // 是否联网搜索
}
```

响应：`Content-Type: text/event-stream`，事件类型（v2.0 新增 reasoning / sources / status）：

```
data: {"status": "searching", "query": "什么是 gitflow？"}     ← web_search=true 时
data: {"sources": [{"title","url","snippet"}, ...]}            ← 搜索成功
data: {"status": "search_failed", "reason": "..."}             ← 搜索失败（降级继续对话）
data: {"reasoning": "用户想了解..."}                            ← R1 思考过程增量
data: {"token": "Git"}                                          ← 正文增量
data: {"error": "..."}                                          ← 任何失败（伴随回滚）
data: [DONE]                                                    ← 正常结束
```

处理流程：

1. 认证 + 校验会话属主（非本人 → `404`，防止越权探测）；
2. 校验 model 白名单；用户消息落库（标题自动生成/更新 updated_at）；
3. **联网搜索**（若开启）：必应检索用户消息 top5 → 发 `sources` 事件 → 结果组装为 system 上下文注入本次请求（**不落库**）；15s 超时或失败 → 发 `search_failed` 后按无搜索继续；
4. 调用 DeepSeek `/chat/completions`（`stream: true`，model 按请求）；
5. R1 时 `delta.reasoning_content` → `{"reasoning"}` 事件并累积；`delta.content` → `{"token"}` 事件并累积；
6. 流正常结束：assistant 消息（content + reasoning）落库，发 `[DONE]`；
7. 失败路径（无 Key / HTTP 错误 / 连接异常）：发 `{"error"}`，**回滚删除已存的用户消息**。

## 6. 前端设计

### 6.1 页面结构

```
未登录:  AuthPage（登录/注册双 Tab 卡片）
已登录:  ┌──────────┬────────────────────────────┐
         │ 侧边栏    │ 聊天主区                     │
         │ +新会话   │ [搜索状态条/错误条]           │
         │ 会话列表  │ 消息列表（Markdown 渲染）      │
         │ (选中/    │  └ 思考面板(R1,可折叠)        │
         │  重命名/  │  └ 来源列表(联网搜索)          │
         │  删除)    │ [模型选择|深度思考|联网搜索]    │
         │ 用户+退出 │ [输入框............] [发送]   │
         └──────────┴────────────────────────────┘
```

### 6.2 组件划分

| 组件 | 职责 |
|------|------|
| `App` | 会话门控：校验本地 token → 未登录渲染 AuthPage，已登录渲染 ChatApp；全局 401 处理 |
| `AuthPage` | 登录/注册 Tab、表单校验、错误提示、登录成功回调 |
| `ChatApp`（原 App 主体） | 会话/消息/流式状态管理、API 调用 |
| `Sidebar` | 会话列表、新会话、**当前用户名 + 退出登录** |
| `ConversationItem` | 会话项：选中、**内联重命名（✏️）**、删除 |
| `ChatWindow` | 消息区 + 设置栏 + 输入区，自动滚动 |
| `MessageBubble` | 气泡：**assistant 内容经 react-markdown 渲染** |
| `ThinkingPanel` | 【v2.0】R1 思考过程折叠面板：标题「深度思考 · N 字」，流式中自动展开并显示动画，可手动折叠 |
| `SourceList` | 【v2.0】联网搜索结果来源（标题+域名，可点击跳转） |
| `SettingsBar` | 【v2.0】模型下拉（V3/R1）+ 深度思考开关 + 联网搜索开关（思考开关与模型双向联动） |
| `InputBar` | 输入框 + 发送，Enter 发送 / Shift+Enter 换行 / 输入法组合态不发送 |

### 6.3 认证与 token 管理

- token 存 `localStorage`；`api.js` 所有请求（含 SSE fetch）自动附加 `Authorization: Bearer`；
- 任何接口返回 `401` → 清除 token、回到登录页并提示「登录已过期，请重新登录」；
- 登录后调用 `/api/auth/me` 获取用户信息展示于侧边栏底部。

### 6.4 Markdown 流式渲染要点

- assistant 气泡内容用 `<ReactMarkdown remarkPlugins={[remarkGfm]}>` 渲染；用户消息保持纯文本；
- 流式期间对**不完整 Markdown**（如未闭合代码块）做容错渲染，token 到达即增量重绘；
- 补充 Markdown 元素样式：代码块（深色底+横向滚动）、表格（边框+斑马纹）、引用、列表、行内代码、链接（新窗口打开）；
- 流式光标 ▍ 渲染在 Markdown 容器之外，避免打断语法解析。

### 6.5 开发环境代理

Vite dev server proxy `/api` → `http://localhost:8000`，与生产 Nginx 行为一致；前端代码统一相对路径。

## 7. 配置项与环境变量

### 7.1 后端 `.env`（模板 `.env.example`，不入库）

| 变量 | 示例 | 说明 |
|------|------|------|
| `DEEPSEEK_API_KEY` | `sk-...` | 必填，否则聊天返回明确错误 |
| `DEEPSEEK_BASE_URL` | `https://api.deepseek.com` | API 基地址；百炼为 `https://dashscope.aliyuncs.com/compatible-mode/v1`【v2.1】 |
| `DEEPSEEK_MODEL` | `deepseek-chat` | 默认模型（请求未指定时使用） |
| `MODEL_CHAT`【v2.1】 | `deepseek-chat` | 逻辑「快速」模型映射的服务商实际模型名（百炼示例：`qwen-plus`） |
| `MODEL_REASONER`【v2.1】 | `deepseek-reasoner` | 逻辑「深度思考」模型映射的实际模型名（百炼示例：`deepseek-v4.1-flash`） |
| `DATABASE_URL` | `mysql+pymysql://root:root123@db:3306/deepseek_chat?charset=utf8mb4` | 容器内指向 `db` |
| `JWT_SECRET` | 随机长字符串【v2.0】 | JWT 签名密钥，生产必改 |
| `JWT_EXPIRE_HOURS` | `168` | token 有效期（默认 7 天） |

### 7.2 Docker Compose `.env`

`MYSQL_ROOT_PASSWORD`、`DEEPSEEK_API_KEY`、`JWT_SECRET`、`FRONTEND_PORT`（默认 8080）。

## 8. 容器化设计

- `frontend/Dockerfile`：多阶段（node:20-alpine 构建 → nginx:alpine 托管 + `/api` 反代，SSE 关缓冲）；
- `backend/Dockerfile`：python:3.13-slim + requirements + uvicorn；
- `docker-compose.yml`：db（mysql:8.0，健康检查，具名卷）→ backend（depends_on db healthy，注入 JWT_SECRET/DEEPSEEK_API_KEY/DATABASE_URL，健康检查 /api/health）→ frontend（depends_on backend healthy，`${FRONTEND_PORT:-8080}:80`）；统一 `app-net` 网络，仅 frontend 对外暴露端口。

## 9. 目录结构（最终交付形态）

```
Deepseek/
├── docs/                    # SPEC.md、PLAN.md
├── frontend/
│   ├── src/                 # App、AuthPage、components/、api.js、styles.css
│   ├── Dockerfile、nginx.conf、package.json、vite.config.js
├── backend/
│   ├── app/                 # main、config、database、models、schemas、deps、routers/
│   ├── tests/smoke_test.py  # SQLite 集成冒烟测试
│   ├── requirements.txt、Dockerfile、.env.example
├── docker-compose.yml
├── .env.example、.gitignore、README.md
```

## 10. 非功能性要求

- **安全**：密码 bcrypt 加盐哈希（永不可逆、不存明文）；JWT 签名 + 过期；`.env`/密钥严禁入库（.gitignore + .dockerignore 双保险）；会话数据按 user_id 强隔离，越权访问返回 404；MySQL 不暴露宿主机端口；Markdown 渲染禁用原始 HTML 注入（react-markdown 默认安全）。
- **健壮性**：搜索超时/失败降级；DeepSeek 超时 60s；流式中断回滚脏数据；数据库不可用时服务可启动并明确报错。
- **可观测**：`/api/health` 容器健康检查；Swagger `/docs` 可交互调试全部接口。
- **兼容性**：Chrome / Edge 现代版本；移动端 ≤720px 自适应。

## 11. 测试策略（对应"无报错无 bug"）

1. **后端集成冒烟测试**（`backend/tests/smoke_test.py`，SQLite 替身，无需 MySQL/Key）：health → 注册 → 重复注册拒绝 → 登录 → 错误密码拒绝 → me → 未认证访问拒绝 → 建会话 → 列表 → 重命名 → 聊天错误路径（无 Key 时 SSE error + 消息回滚验证）→ 删除会话；
2. **前端构建验证**：`npm run build` 零错误零警告作为编译级保证；
3. **联网搜索单测**：直接调用搜索函数验证返回结构（依赖外网）；
4. **容器端到端**（Docker 就绪后）：`docker compose up -d --build` → 三容器 healthy → 浏览器注册登录 → 真实对话验证四类功能。