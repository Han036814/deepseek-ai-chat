# DeepSeek AI 聊天应用 — 项目计划文档（PLAN）

> 版本：v2.0 ｜ 日期：2026-12-23 ｜ 关联文档：[SPEC.md](./SPEC.md)
> v2.0 变更：新增功能需求（登录注册、Markdown 渲染、深度思考、联网搜索、模型切换、会话重命名）对应任务 T6–T12

## 1. 任务分解（WBS）

每个任务对应一个 `feature/*` 分支（从 dev 拉出，`--no-ff` 合并回 dev 后删除分支）。

### ✅ 已完成（v1.0 范围）

| 任务 | 分支 | 交付物 | 状态 |
|------|------|--------|------|
| T1 项目文档与骨架 | `feature/docs` | SPEC/PLAN v1.0、README、.gitignore | ✅ 已合并 |
| T2 后端基础 | `feature/backend` | FastAPI 会话 CRUD + SSE 聊天 + MySQL | ✅ 已合并（冒烟通过） |
| T3 前端基础 | `feature/frontend` | React 聊天界面（会话/流式/历史） | ✅ 已合并（构建通过） |
| T4 容器化 | `feature/docker` | Dockerfile×2、nginx.conf、docker-compose.yml | ✅ 已合并（YAML 校验通过，待 Docker 环境实测） |

### 🆕 v2.0 功能任务（T6–T12 已全部完成并合并回 dev，2026-12-23）

| 任务 | 分支 | 内容 | 验收标准 | 对应分值 |
|------|------|------|----------|----------|
| T6 文档升级 v2.0 | `feature/docs-v2` | SPEC/PLAN 增补新功能规格与计划 | 文档覆盖全部 7 项功能需求 | — |
| T7 登录注册 | `feature/auth` | users 表、bcrypt、JWT（register/login/me）、会话按用户隔离、前端 AuthPage + token 管理 + 退出登录 | 冒烟测试：注册/重复注册/登录/错误密码/未认证 401/隔离 全通过 | 10 |
| T8 Markdown 流式渲染 | `feature/markdown` | react-markdown + remark-gfm + 元素样式，流式增量渲染 | assistant 回复代码块/表格/列表正确渲染，构建通过 | 5 |
| T9 模型切换 | `feature/model-switch` | 后端 model 白名单参数、前端模型下拉 + 设置栏 | V3/R1 可切换并正确传参，非法模型 400 | 5 |
| T10 深度思考 | `feature/deep-thinking` | R1 reasoning_content 流式事件、messages.reasoning 持久化、前端 ThinkingPanel 折叠面板 | R1 对话思考过程实时展示、刷新后可回看 | 10 |
| T11 联网搜索 | `feature/web-search` | 必应搜索封装（httpx+lxml，国内可用免 Key）、sources/searching 事件、上下文注入、前端搜索开关 + 来源展示 + 失败降级 | 开启搜索后显示来源链接；断网/失败时降级不报错 | 10 |
| T12 会话重命名 | `feature/conversation-mgmt` | PUT 重命名接口、前端内联编辑 | 重命名生效且刷新后保持；非本人会话 404 | 5 |
| T13 远程交付 | — | GitHub 建仓、main 保护、推 dev、PR 合并 | main 受保护（禁推/禁删/必须 PR）；PR 记录存在 | 15（流程规范第4、5条） |

**执行顺序**：T6 → T7 → T8 → T9 → T10 → T11 → T12 →（Docker 就绪后容器端到端验证）→ T13。

### 🆕 v2.1 增量任务

| 任务 | 分支 | 内容 | 验收标准 | 状态 |
|------|------|------|----------|------|
| T14 LLM 服务商切换 | `feature/bailian-provider` | `.env` 可配置接入阿里云百炼（OpenAI 兼容接口）：`MODEL_CHAT`/`MODEL_REASONER` 逻辑模型名→实际模型名映射、`GET /api/models` 动态下拉、compose 注入 | **真实链路测试 21 项全过**（快速聊天/深度思考 reasoning 流/联网搜索 sources/落库） | ✅ |

## 2. GitFlow 工作流规范（强制遵守）

### 2.1 分支模型

```
main    ●──────────────────────────────────────●   ← 受保护：仅接受 PR 合并
         \                                    ↑
dev       ●─●─●─●─●─●─●─●─●─●─●─●─●─●─────────┘   ← 集成分支
           \  \  \      \
feature/    ●  ●  ●      ●  ●  ●  ●               ← 每任务一分支：dev 拉出 → 合并回 dev → 删除
```

### 2.2 强制规则

1. **main**：禁止直接修改、提交、推送；只通过 PR 从 dev 合入；
2. **dev**：唯一集成分支，feature 完成后合并到此（`--no-ff` 保留合并节点）；
3. **feature/**：命名 `feature/<任务短名>`；必须基于 dev 最新状态；完成后合并回 dev 并删除；
4. **禁止**：直接 push main、feature 间互并、force push dev/main。

### 2.3 提交规范（Conventional Commits）

`feat:` 新功能 ｜ `fix:` 修复 ｜ `docs:` 文档 ｜ `chore:` 构建/杂项 ｜ `style:` 样式 ｜ `test:` 测试

### 2.4 远程保护（GitHub，T13 执行）

Settings → Branches → protection rule → `main`：Require a pull request before merging ✅；Allow deletions ❌；Allow force pushes ❌。

## 3. 里程碑

| 里程碑 | 内容 | 任务 | 状态 |
|--------|------|------|------|
| M1 | 文档 + 骨架 + 基础前后端 + 容器文件 | T1–T4 | ✅ 完成 |
| M2 | 登录注册（多用户隔离） | T7 | ✅ 完成（冒烟测试通过） |
| M3 | Markdown 渲染 + 模型切换 | T8–T9 | ✅ 完成（SSR 渲染测试 11 项通过） |
| M4 | 深度思考 + 联网搜索 | T10–T11 | ✅ 完成（必应搜索实测国内可达） |
| M5 | 会话重命名 + 全量测试 | T12 + 冒烟 | ✅ 完成（冒烟 32 项全过） |
| M6 | Docker 端到端验证 | T4 实测 | ⏳（等 Docker Desktop） |
| M7 | 远程仓库 + 分支保护 + PR 交付 | T13 | ✅ 完成（2026-12-23：仓库已建、main 保护生效、PR #1 已合并） |

## 4. 依赖与风险

| 风险/依赖 | 影响 | 应对 |
|-----------|------|------|
| Docker Desktop 未安装 | M6 无法实测 | 文件已就绪+YAML 校验；用户安装后立即验证 |
| GitHub Token 未提供 | T13 阻塞 | 用户创建 classic PAT（repo scope）后全自动执行 |
| DeepSeek API Key 未提供 | 真实对话不可用 | 无 Key 时返回明确错误（已实现）；引导用户平台注册充值 |
| DuckDuckGo（ddgs）国内网络不可达（实测超时） | 联网搜索无法使用 | **已改在必应结果页解析方案**（实测国内 0.7s 可达）；15s 超时 + 失败降级为普通对话 + 前端提示 |
| bcrypt/PyJWT/lxml 版本兼容 | 构建失败 | 锁定实测可用的版本号写入 requirements.txt |
| v1→v2 数据库结构变更 | 旧库缺列报错 | 全新部署无影响；旧库 `docker compose down -v` 重建（README 注明） |
| GitHub 网络 | 推送慢 | 重试 / 代理 |

## 5. 验收对照表

### 5.1 开发流程规范（50 分）

| 规范要求 | 分值 | 落实 | 状态 |
|----------|------|------|------|
| 1. React/FastAPI/MySQL 前后端初始化配置 | 5 | T2/T3/T4 | ✅ |
| 2. 规格设计文件、计划文档 | 5 | docs/SPEC.md、docs/PLAN.md（v2.0） | ✅ |
| 3. GitFlow：main/dev/feature，main 禁改，任务走 feature→dev | 10 | §2 + 全部合并记录（git log 可查） | ✅ |
| 4. 推送 dev，PR 合并到 main | 10 | T13 | ✅（[PR #1](https://github.com/Han036814/deepseek-ai-chat/pull/1) 已合并） |
| 5. 远程 main 保护：禁删/禁推/必须 PR | 5 | T13 | ✅（保护规则已验证生效） |
| 6. Docker 容器化部署 | 5 | T4 文件 + M6 实测 | ⏳ 文件✅ |
| 7. AI 生成前后端 Dockerfile | 5 | frontend/Dockerfile、backend/Dockerfile | ✅ |
| 8. Docker Compose 编排三容器 | 5 | docker-compose.yml（db+backend+frontend） | ✅ 文件 / ⏳ 实测 |

### 5.2 功能需求（50 分）

| 功能 | 分值 | 落实任务 | 状态 |
|------|------|----------|------|
| 1. 所有功能运行正常无报错无 bug | 5 | 冒烟测试（T7+）+ 构建验证 + M6 端到端 | ✅ 冒烟 33/33 + 渲染 11/11 + **真实链路 21/21**（百炼 API 实测），容器端到端⏳ |
| 2. 登录、注册 | 10 | T7 | ✅（冒烟：注册/查重/登录/401/隔离 全过） |
| 3. Markdown 流式渲染输出 | 5 | T8 | ✅（SSR 渲染测试 11 项全过） |
| 4. 深度思考 | 10 | T10 | ✅（R1 reasoning 流式 + 面板 + 持久化） |
| 5. 联网搜索 | 10 | T11 | ✅（必应实测 5 条结果 + 降级路径） |
| 6. 会话管理 | 5 | T2/T3（增删切换）+ T12（重命名） | ✅（冒烟：重命名/越权防护 全过） |
| 7. 模型切换 | 5 | T9 | ✅（白名单校验 + 前端联动） |

## 6. 交付清单

- [x] docs/SPEC.md、docs/PLAN.md（v2.0）
- [x] 登录注册（多用户隔离 + JWT）
- [x] Markdown 流式渲染
- [x] 深度思考面板（R1）
- [x] 联网搜索（必应来源展示 + 降级）
- [x] 模型切换（V3/R1）
- [x] 会话重命名
- [x] 冒烟测试全绿（32/32）+ 渲染测试全绿（11/11）+ `npm run build` 零错误
- [ ] Docker 三容器端到端验证（等 Docker Desktop 安装）
- [x] GitHub 远程仓库 `Han036814/deepseek-ai-chat`（main 受保护：禁删/禁推/必须 PR）+ PR #1 已合并
- [x] README（含部署说明、旧库重建提示）