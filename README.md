# DeepSeek AI 聊天应用

基于 **React + FastAPI + MySQL** 的全栈 AI 聊天应用，对接 DeepSeek API，支持多会话管理、SSE 流式对话与历史持久化，使用 **Docker Compose** 一键容器化部署。

## 技术栈

| 层 | 技术 |
|----|------|
| 前端 | React 18 + Vite |
| 后端 | FastAPI + Uvicorn + SQLAlchemy |
| 数据库 | MySQL 8.0 |
| 部署 | Docker + Docker Compose + Nginx |

## 项目文档

- [规格设计文档（SPEC）](docs/SPEC.md)
- [项目计划文档（PLAN）](docs/PLAN.md)

## 目录结构

```
Deepseek/
├── docs/              # 规格与计划文档
├── frontend/          # React 前端（含 Dockerfile、nginx.conf）
├── backend/           # FastAPI 后端（含 Dockerfile）
├── docker-compose.yml # 三容器编排：frontend + backend + db
└── README.md
```

## 快速开始（Docker 部署）

> 前置条件：已安装 Docker Desktop；已准备 DeepSeek API Key。

```bash
# 1. 复制环境变量模板并填写配置
cp .env.example .env        # 填入 DEEPSEEK_API_KEY、MYSQL_ROOT_PASSWORD

# 2. 一键构建并启动三个容器
docker compose up -d --build

# 3. 访问应用
#    前端页面: http://localhost:8080
#    后端文档: 容器内部 8000 端口（经 Nginx /api 代理）
```

## 本地开发

```bash
# 启动数据库
docker compose up -d db

# 后端（backend/ 目录）
pip install -r requirements.txt
copy .env.example .env      # 填写 DEEPSEEK_API_KEY，DATABASE_URL 指向 localhost
uvicorn app.main:app --reload --port 8000

# 前端（frontend/ 目录）
npm install
npm run dev                 # 访问 http://localhost:5173（/api 已代理到 8000）
```

## 开发流程（GitFlow）

本项目严格执行 GitFlow 分支规范：

- `main`：受保护主分支，**禁止**直接提交/推送，仅接受来自 `dev` 的 PR 合并；
- `dev`：集成分支，日常开发基线；
- `feature/*`：每个任务从 `dev` 拉出独立分支（如 `feature/backend`），完成后合并回 `dev`。

详见 [docs/PLAN.md](docs/PLAN.md) 第 2 节。