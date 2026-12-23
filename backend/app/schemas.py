"""Pydantic 请求 / 响应模型。"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


# ===== 认证 =====


class RegisterRequest(BaseModel):
    """注册请求。"""

    username: str = Field(..., min_length=3, max_length=20, description="用户名（3–20 字符）")
    password: str = Field(..., min_length=6, max_length=72, description="密码（6–72 字符，bcrypt 上限）")


class LoginRequest(BaseModel):
    """登录请求。"""

    username: str = Field(..., min_length=1, max_length=50)
    password: str = Field(..., min_length=1, max_length=72)


class UserOut(BaseModel):
    """用户信息响应（不含密码哈希）。"""

    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    created_at: datetime


class TokenResponse(BaseModel):
    """注册/登录成功响应：JWT + 用户信息。"""

    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ===== 会话 / 消息 =====


class ConversationCreate(BaseModel):
    """创建会话请求体（title 可选）。"""

    title: str | None = Field(
        default=None, max_length=200, description="会话标题，缺省时为「新会话」"
    )


class ConversationUpdate(BaseModel):
    """会话重命名请求体。"""

    title: str = Field(..., min_length=1, max_length=200, description="新标题（1–200 字符）")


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
    reasoning: str | None = None  # R1 深度思考过程（普通模型为 null）
    created_at: datetime


class ChatRequest(BaseModel):
    """聊天请求体。"""

    message: str = Field(..., min_length=1, max_length=8000, description="用户消息内容")
    model: str = Field(
        default="deepseek-chat",
        description="模型：deepseek-chat（V3 快速）/ deepseek-reasoner（R1 深度思考）",
    )
    web_search: bool = Field(
        default=False, description="是否联网搜索（DuckDuckGo，结果注入上下文并展示来源）"
    )