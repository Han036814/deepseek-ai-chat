"""流式聊天路由：代理 DeepSeek API，以 SSE 形式向前端逐 token 返回。

处理流程（对应 SPEC 5.6）：
1. 校验会话存在，用户消息落库（标题自动取首条消息前 20 字）；
2. 读取会话历史，调用 DeepSeek /chat/completions（stream=true）；
3. 逐块透传 token，累积完整回复；
4. 流正常结束后 assistant 回复落库，发送 [DONE]；
5. 任何失败路径（无 Key / HTTP 错误 / 连接异常）发送 error 事件，
   并回滚删除刚存入的用户消息，避免悬空数据。
"""

import json
import logging
from datetime import datetime

import httpx
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse
from sqlalchemy import select

from ..config import settings
from ..database import SessionLocal
from ..deps import get_current_user
from ..models import Conversation, Message, User
from ..schemas import ChatRequest
from ..search import build_search_context, web_search

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/conversations", tags=["chat"])

DEFAULT_TITLE = "新会话"

# 模型白名单（模型切换）：deepseek-chat=V3 快速对话，deepseek-reasoner=R1 深度思考
ALLOWED_MODELS = {"deepseek-chat", "deepseek-reasoner"}

# SSE 响应头：X-Accel-Buffering 确保 Nginx 不缓冲流式输出
SSE_HEADERS = {
    "Cache-Control": "no-cache",
    "Connection": "keep-alive",
    "X-Accel-Buffering": "no",
}


def sse_event(data: dict | str) -> str:
    """编码一条 SSE 事件。"""
    payload = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    return f"data: {payload}\n\n"


def _rollback_user_message(message_id: int) -> None:
    """聊天失败时删除已落库的用户消息，保持数据一致。"""
    db = SessionLocal()
    try:
        msg = db.get(Message, message_id)
        if msg is not None:
            db.delete(msg)
            db.commit()
    finally:
        db.close()


@router.post("/{conversation_id}/chat", summary="流式聊天（SSE）")
async def chat(
    conversation_id: int,
    payload: ChatRequest,
    current_user: User = Depends(get_current_user),
):
    user_text = payload.message.strip()
    if not user_text:
        raise HTTPException(status_code=400, detail="消息内容不能为空")

    # 模型白名单校验（非法模型 → 400，不泄露内部配置）
    model = payload.model
    if model not in ALLOWED_MODELS:
        raise HTTPException(
            status_code=400,
            detail=f"不支持的模型：{model}。允许值：{', '.join(sorted(ALLOWED_MODELS))}",
        )

    # 逻辑模型名 → 服务商实际模型名（支持 DeepSeek 官方 / 阿里云百炼等兼容接口）
    api_model = settings.model_chat if model == "deepseek-chat" else settings.model_reasoner

    # ---- 阶段一：校验会话属主、用户消息落库、加载历史（短会话，用完即关）----
    db = SessionLocal()
    try:
        conversation = db.get(Conversation, conversation_id)
        if conversation is None or conversation.user_id != current_user.id:
            # 非本人会话一律 404，不泄露会话是否存在
            raise HTTPException(status_code=404, detail="会话不存在")

        user_msg = Message(conversation_id=conversation_id, role="user", content=user_text)
        db.add(user_msg)
        conversation.updated_at = datetime.now()
        if conversation.title == DEFAULT_TITLE:
            conversation.title = user_text[:20]
        db.commit()
        user_msg_id = user_msg.id

        history = db.scalars(
            select(Message)
            .where(Message.conversation_id == conversation_id)
            .order_by(Message.id)
        ).all()
        deepseek_messages = [{"role": m.role, "content": m.content} for m in history]
    finally:
        db.close()

    # ---- 阶段二：API Key 缺失 → 回滚并返回错误事件 ----
    if not settings.deepseek_api_key:
        _rollback_user_message(user_msg_id)
        logger.warning("DEEPSEEK_API_KEY 未配置，无法调用 DeepSeek API")

        async def missing_key_stream():
            yield sse_event({"error": "未配置 DEEPSEEK_API_KEY，请在 backend/.env 中填写后重启服务"})

        return StreamingResponse(
            missing_key_stream(), media_type="text/event-stream", headers=SSE_HEADERS
        )

    # ---- 阶段三：代理 DeepSeek 流式响应 ----
    async def deepseek_stream():
        collected: list[str] = []        # 正文增量
        reasoning_parts: list[str] = []  # R1 深度思考增量
        db = SessionLocal()
        try:
            # ---- 联网搜索（可选）：先搜索再对话；失败自动降级 ----
            api_messages = list(deepseek_messages)
            if payload.web_search:
                yield sse_event({"status": "searching", "query": user_text})
                search_results = await web_search(user_text)
                if search_results:
                    yield sse_event({"sources": search_results})
                    # 搜索结果作为 system 上下文注入本次请求（不落库）
                    api_messages.insert(
                        0,
                        {"role": "system", "content": build_search_context(search_results)},
                    )
                else:
                    yield sse_event(
                        {"status": "search_failed", "reason": "无有效结果或搜索服务不可用"}
                    )

            async with httpx.AsyncClient(
                timeout=httpx.Timeout(60.0, connect=10.0)
            ) as client:
                async with client.stream(
                    "POST",
                    f"{settings.deepseek_base_url.rstrip('/')}/chat/completions",
                    headers={
                        "Authorization": f"Bearer {settings.deepseek_api_key}",
                        "Content-Type": "application/json",
                    },
                    json={
                        "model": api_model,
                        "messages": api_messages,
                        "stream": True,
                    },
                ) as resp:
                    if resp.status_code != 200:
                        body = (await resp.aread()).decode("utf-8", errors="replace")[:300]
                        logger.error("DeepSeek API 返回 HTTP %s: %s", resp.status_code, body)
                        yield sse_event({"error": f"DeepSeek API 调用失败（HTTP {resp.status_code}）：{body}"})
                        return

                    async for line in resp.aiter_lines():
                        if not line.startswith("data:"):
                            continue
                        data = line[len("data:"):].strip()
                        if data == "[DONE]":
                            break
                        try:
                            chunk = json.loads(data)
                            delta = chunk["choices"][0].get("delta", {})
                            token = delta.get("content")
                            reasoning = delta.get("reasoning_content")  # 仅 R1 返回
                        except (json.JSONDecodeError, KeyError, IndexError):
                            continue
                        if reasoning:
                            reasoning_parts.append(reasoning)
                            yield sse_event({"reasoning": reasoning})
                        if token:
                            collected.append(token)
                            yield sse_event({"token": token})

            # 流正常结束：assistant 完整回复（含思考过程）落库
            db.add(
                Message(
                    conversation_id=conversation_id,
                    role="assistant",
                    content="".join(collected),
                    reasoning="".join(reasoning_parts) or None,
                )
            )
            conv = db.get(Conversation, conversation_id)
            if conv is not None:
                conv.updated_at = datetime.now()
            db.commit()
            yield sse_event("[DONE]")
        except httpx.HTTPError as exc:
            logger.exception("连接 DeepSeek API 失败")
            _rollback_user_message(user_msg_id)
            yield sse_event({"error": f"无法连接 DeepSeek API：{exc}"})
        finally:
            db.close()

    return StreamingResponse(
        deepseek_stream(), media_type="text/event-stream", headers=SSE_HEADERS
    )