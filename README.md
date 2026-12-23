# DeepSeek AI 聊天应用

> 📦 远程仓库：<https://github.com/Han036814/deepseek-ai-chat> ｜ 首次交付 PR：[#1](https://github.com/Han036814/deepseek-ai-chat/pull/1)（已合并，main 受保护）

基于 **React + FastAPI + MySQL** 的全栈 AI 聊天应用，对接 DeepSeek API。支持多用户登录注册、多会话管理、SSE 流式对话、Markdown 渲染、深度思考（R1）、联网搜索与模型切换，使用 **Docker Compose** 一键容器化部署。

## ✨ 功能特性

- 🔐 **登录 / 注册**：bcrypt 密码哈希 + JWT 登录态（7 天有效），会话数据按用户隔离
- 💬 **流式聊天**：SSE 逐 token 实时输出，中断/失败自动回滚脏数据
- 📝 **Markdown 渲染**：AI 回复流式增量渲染（标题/列表/代码块/表格/引用，GFM 支持）
- 🧠 **深度思考**：DeepSeek-R1 思考过程实时流式展示，可折叠面板，随消息持久化
- 🌐 **联网搜索**：必应检索（国内可用、免 API Key），来源链接展示，失败自动降级
- 🔀 **模型切换**：DeepSeek-V3（快速）/ DeepSeek-R1（深度思考）下拉与开关联动
- 🗂 **会话管理**：新建 / 切换 / 内联重命名 / 删除（级联清理），历史持久化到 MySQL
- 🐳 **容器化**：前端（Nginx 多阶段构建）+ 后端 + MySQL 三容器编排，健康检查与数据卷持久化

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | React 18 + Vite 5 + react-markdown |
| 后端 | FastAPI + Uvicorn + SQLAlchemy 2 + PyMySQL |
| LLM 服务 | DeepSeek 官方 API / **阿里云百炼**（OpenAI 兼容，`.env` 一键切换，代码零改动） |
| 认证 | PyJWT（HS256）+ bcrypt |
| 数据库 | MySQL 8.0 |
| 部署 | Docker + Docker Compose + Nginx |

## 项目文档

- [规格设计文档（SPEC v2.0）](docs/SPEC.md)
- [项目计划文档（PLAN v2.0）](docs/PLAN.md)

## 目录结构

```
Deepseek/
├── docs/                    # SPEC / PLAN 文档
├── frontend/                # React 前端（Dockerfile、nginx.conf）
│   ├── src/                 # App、AuthPage、components/、api.js
│   └── scripts/             # Markdown 渲染冒烟测试
├── backend/                 # FastAPI 后端（Dockerfile）
│   ├── app/                 # main、config、models、schemas、deps、search、routers/
│   └── tests/               # API 集成冒烟测试（SQLite 替身）
├── docker-compose.yml       # 三容器编排：frontend + backend + db
└── README.md
```

## 快速开始（Docker 部署）

> 前置条件：已安装 Docker Desktop；已准备 DeepSeek API Key（https://platform.deepseek.com）。

```bash
# 1. 复制环境变量模板并填写配置
cp .env.example .env         # 填入 DEEPSEEK_API_KEY、MYSQL_ROOT_PASSWORD、JWT_SECRET

# 2. 一键构建并启动三个容器
docker compose up -d --build

# 3. 访问应用
#    前端页面: http://localhost:8080
```

> ⚠️ 如果你曾用 v1.0 的旧数据卷运行过本项目，升级到 v2.0 需先重建数据库：`docker compose down -v`（会清空会话数据）。

## 本地开发

```bash
# 启动数据库
docker compose up -d db

# 后端（backend/ 目录）
python -m venv .venv && .venv/Scripts/pip install -r requirements.txt
copy .env.example .env       # 填写 DEEPSEEK_API_KEY 等
.venv/Scripts/uvicorn app.main:app --reload --port 8000   # Swagger: http://localhost:8000/docs

# 前端（frontend/ 目录）
npm install
npm run dev                  # http://localhost:5173（/api 已代理到 8000）
```

## 测试

```bash
# 后端集成冒烟测试（32 项：认证/隔离/CRUD/重命名/聊天错误路径，SQLite 替身无需 MySQL 和 Key）
cd backend && .venv/Scripts/python.exe tests/smoke_test.py

# 前端 Markdown 渲染测试（11 项，Node SSR）
cd frontend && node scripts/markdown_smoke.mjs

# 前端生产构建验证
cd frontend && npm run build
```

## 开发流程（GitFlow）

本项目严格执行 GitFlow 分支规范：

- `main`：受保护主分支，**禁止**直接提交/推送，仅接受来自 `dev` 的 PR 合并；
- `dev`：集成分支，日常开发基线；
- `feature/*`：每个任务从 `dev` 拉出独立分支（`feature/auth`、`feature/web-search` 等），完成后 `--no-ff` 合并回 `dev` 并删除。

详见 [docs/PLAN.md](docs/PLAN.md) 第 2 节。