"""FastAPI 应用入口：CORS、路由注册、启动自动建表、健康检查。"""

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import Base, engine
from .routers import auth, chat, conversations

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # 启动时自动建表（演示场景；生产应使用 Alembic 等迁移工具）
    try:
        Base.metadata.create_all(bind=engine)
        logger.info("数据库表检查/创建完成")
    except Exception:
        logger.exception("数据库连接失败，跳过建表（请确认 MySQL 已启动）")
    yield


app = FastAPI(
    title="DeepSeek AI 聊天应用 API",
    description="基于 DeepSeek API 的全栈聊天服务：会话管理 + SSE 流式对话 + MySQL 持久化",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS：本地开发前端直连 8000 端口时需要；生产经 Nginx 同源代理
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(conversations.router)
app.include_router(chat.router)


@app.get("/api/health", tags=["health"], summary="健康检查")
def health() -> dict:
    return {"status": "ok"}


@app.get("/api/models", tags=["models"], summary="可用模型列表（供前端模型切换下拉）")
def list_models() -> list[dict]:
    """返回逻辑模型 ID 与服务商实际模型名标签（由 MODEL_CHAT/MODEL_REASONER 配置生成）。"""
    from .config import settings

    return [
        {"id": "deepseek-chat", "label": f"{settings.model_chat}（快速）"},
        {"id": "deepseek-reasoner", "label": f"{settings.model_reasoner}（深度思考）"},
    ]