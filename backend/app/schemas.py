"""Pydantic 请求 / 响应模型。"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ConversationCreate(BaseModel):
    """创建会话请求体（title 可选）。"""

    title: str | None = Field(
        default=None, max_length=200, description="会话标题，缺省时为「新会话」"
    )


class ConversationOut(BaseModel):
    """会话响应。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0


class MessageOut(BaseModel):
    """消息响应。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    role: str
    content: str
    created_at: datetime


class ChatRequest(BaseModel):
    """聊天请求体。"""

    message: str = Field(..., min_length=1, max_length=8000, description="用户消息内容")