# DeepSeek AI 聊天应用 — 项目计划文档（PLAN）

> 版本：v1.0 ｜ 日期：2026-12-23 ｜ 关联文档：[SPEC.md](./SPEC.md)

## 1. 任务分解（WBS）

每个任务对应一个独立的 `feature/*` 分支，开发完成后合并回 `dev`。

### T1 项目文档与仓库骨架（分支：`feature/docs`）

- **目标**：产出规格设计文档、计划文档，建立仓库基础规范。
- **交付物**：`docs/SPEC.md`、`docs/PLAN.md`、`README.md`、`.gitignore`
- **验收标准**：文档覆盖架构、数据库、API、前端、容器化设计；`.gitignore` 排除 `.env`、`node_modules`、`__pycache__` 等。

### T2 后端开发（分支：`feature/backend`）

- **目标**：实现 FastAPI 后端全部接口。
- **交付物**：
  - `backend/app/`：config、database、models、schemas、main
  - `backend/app/routers/`：conversations.py（会话 CRUD）、chat.py（SSE 流式聊天）
  - `backend/requirements.txt`、`backend/.env.example`
- **验收标准**：
  - 6 个接口符合 SPEC 第 5 节规格；
  - `/docs`（Swagger）可访问；
  - 聊天接口正确代理 DeepSeek 流式响应，消息正确落库；
  - API Key 缺失时返回明确错误且不产生脏数据。

### T3 前端开发（分支：`feature/frontend`）

- **目标**：实现 React 聊天界面。
- **交付物**：Vite + React 项目（`frontend/`），组件见 SPEC 6.2，含 Vite 代理配置与样式。
- **验收标准**：
  - 会话的新建/切换/删除可用；
  - 聊天流式逐字渲染正常；
  - `npm run build` 无错误；
  - 刷新页面后历史消息可恢复。

### T4 容器化（分支：`feature/docker`）

- **目标**：Docker 化并编排三个容器。
- **交付物**：
  - `frontend/Dockerfile`（多阶段：node 构建 + nginx 托管）、`frontend/nginx.conf`
  - `backend/Dockerfile`
  - `docker-compose.yml`（db + backend + frontend，健康检查、数据卷、网络）
  - `.env.example`、README 部署章节
- **验收标准**：
  - `docker compose up -d --build` 一键启动；
  - 三容器状态 healthy/running；
  - 浏览器访问 `http://localhost:8080` 可正常聊天；
  - 重启容器后会话数据不丢失（具名卷）。

### T5 远程仓库与 PR 交付

- **目标**：完成远程协作与合并流程。
- **步骤**：
  1. GitHub 创建远程仓库（空仓库，不初始化 README）；
  2. 配置 **main 分支保护**：禁止直接推送、禁止删除、合并必须通过 PR（对应规范第 5 条）；
  3. 推送 `dev` 分支到远程；
  4. 发起 PR：`dev` → `main`，评审后合并（对应规范第 4 条）；
  5. 验证 main 分支保护生效（直接 push main 被拒绝）。
- **验收标准**：远程 main 受保护；PR 记录存在；本地 main 与远程同步。

## 2. GitFlow 工作流规范（全员强制遵守）

### 2.1 分支模型

```
main    ●──────────────────────────────●  ← 仅接受 PR 合并，禁止直接 commit/push
         \                            ↑
dev       ●──●──●──●──●──●──●──●─────┘  ← 集成分支，PR 合并时 squash/merge 均可
           \      \      \
feature/   ●─●    ●─●    ●─●           ← 每个任务一个分支，从 dev 拉出，完成后并回 dev
```

### 2.2 强制规则

1. **main 分支**：受保护分支，**不允许**直接修改、提交、推送；只通过 PR 从 dev 合入。
2. **dev 分支**：唯一集成分支；所有 feature 完成后合并到此。
3. **feature 分支**：
   - 命名：`feature/<任务短名>`，如 `feature/backend`、`feature/docker`；
   - 必须从 `dev` 最新状态拉出；
   - 开发完毕合并回 `dev`，使用 `--no-ff` 保留合并记录；
   - 合并后删除该 feature 分支。
4. **禁止**：向 main 直接 push；在 feature 分支之间互相合并；force push 到 dev/main。

### 2.3 提交规范（Conventional Commits）

| 前缀 | 用途 | 示例 |
|------|------|------|
| `docs:` | 文档 | `docs: 添加规格设计文档与计划文档` |
| `feat:` | 新功能 | `feat: 实现会话CRUD与流式聊天接口` |
| `fix:` | 缺陷修复 | `fix: 修复流式中断后的脏数据问题` |
| `chore:` | 杂项/构建 | `chore: 添加docker-compose编排` |
| `style:` | 样式 | `style: 优化消息气泡布局` |

### 2.4 远程保护配置（GitHub）

- Settings → Branches → Add branch protection rule → `main`：
  - ✅ Require a pull request before merging（合并必须走 PR）
  - ✅ 禁止 force push / 禁止删除分支（Restrict deletions / Allow force pushes: off）

## 3. 里程碑

| 里程碑 | 内容 | 对应任务 | 计划完成 |
|--------|------|----------|----------|
| M1 | 文档就绪，仓库骨架完成 | T1 | 2026-12-23 |
| M2 | 后端接口全部可用（Swagger 自测通过） | T2 | 2026-12-23 |
| M3 | 前端完成，前后端联调通过 | T3 | 2026-12-23 |
| M4 | 容器化部署成功，一键启动 | T4 | 2026-12-23 |
| M5 | 远程仓库、分支保护、PR 合并交付 | T5 | 2026-12-23 |

## 4. 依赖与风险

| 风险/依赖 | 影响 | 应对措施 |
|-----------|------|----------|
| 本机未安装 Docker | T4 无法验证 | 需安装 Docker Desktop（WSL2）；文件先行编写，安装后立即验证 |
| 需要 DeepSeek API Key | 聊天功能无法真实调用 | `.env` 配置注入；无 Key 时后端返回明确错误提示，不影响其余功能验收 |
| 本机未安装 MySQL | 本地直跑后端受限 | 数据库统一走 MySQL 容器；本地开发也通过 `docker compose up db` 提供 |
| GitHub 网络访问 | 推送/PR 可能缓慢 | 使用代理或重试；仓库保持小而精简 |
| gh CLI 未安装 | 无法命令行建仓库/PR | 可选：网页手动创建仓库与 PR，或使用 Git PAT 推送 |

## 5. 验收对照表（开发规范 50 分）

| 规范要求 | 分值 | 落实位置 |
|----------|------|----------|
| 1. 前后端分别初始化配置（React/FastAPI/MySQL） | 5 | T2、T3、T4 |
| 2. 产出规格设计文件、计划文档 | 5 | T1（docs/SPEC.md、docs/PLAN.md） |
| 3. GitFlow：main/dev/feature，main 禁改，任务走 feature→dev | 10 | 本文档 §2 + 各任务分支记录 |
| 4. 功能完成后推送 dev，PR 合并到 main | 10 | T5 |
| 5. 远程 main 保护：禁删、禁推、合并必须 PR | 5 | T5（GitHub 分支保护规则） |
| 6. Docker 容器化部署 | 5 | T4 |
| 7. AI 生成前后端 Dockerfile | 5 | T4（frontend/Dockerfile、backend/Dockerfile） |
| 8. Docker Compose 编排前端/后端/数据库三容器 | 5 | T4（docker-compose.yml） |

## 6. 交付清单

- [ ] `docs/SPEC.md`、`docs/PLAN.md`
- [ ] `frontend/`（React 应用，可构建）
- [ ] `backend/`（FastAPI 应用，Swagger 可用）
- [ ] `frontend/Dockerfile`、`backend/Dockerfile`、`docker-compose.yml`
- [ ] GitHub 远程仓库（main 受保护）+ 已合并的 PR
- [ ] `README.md`（含本地开发与 Docker 部署说明）