"""会话管理路由：列表 / 创建 / 删除 / 消息查询（均需认证，按用户隔离）。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import Conversation, Message, User
from ..schemas import (
    ConversationCreate,
    ConversationOut,
    ConversationUpdate,
    MessageOut,
)

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _get_owned_conversation(
    conversation_id: int, current_user: User, db: Session
) -> Conversation:
    """获取会话并校验属主；不存在或非本人 → 404（不泄露会话是否存在）。"""
    conv = db.get(Conversation, conversation_id)
    if conv is None or conv.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="会话不存在")
    return conv


def _conversation_dict(conv: Conversation, message_count: int) -> dict:
    return {
        "id": conv.id,
        "title": conv.title,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
        "message_count": message_count,
    }


@router.get("", response_model=list[ConversationOut], summary="会话列表")
def list_conversations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """返回当前用户的会话（含消息数），按最近活跃时间倒序。"""
    stmt = (
        select(Conversation, func.count(Message.id).label("message_count"))
        .outerjoin(Message, Message.conversation_id == Conversation.id)
        .where(Conversation.user_id == current_user.id)
        .group_by(Conversation.id)
        .order_by(Conversation.updated_at.desc())
    )
    return [_conversation_dict(conv, count) for conv, count in db.execute(stmt).all()]


@router.post(
    "",
    response_model=ConversationOut,
    status_code=201,
    summary="创建会话",
)
def create_conversation(
    payload: ConversationCreate | None = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """为当前用户创建新会话；可指定标题，缺省为「新会话」。"""
    title = "新会话"
    if payload is not None and payload.title and payload.title.strip():
        title = payload.title.strip()[:200]

    conv = Conversation(user_id=current_user.id, title=title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _conversation_dict(conv, 0)


@router.put(
    "/{conversation_id}", response_model=ConversationOut, summary="重命名会话"
)
def rename_conversation(
    conversation_id: int,
    payload: ConversationUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """重命名本人会话（1–200 字符）。"""
    conv = _get_owned_conversation(conversation_id, current_user, db)
    title = payload.title.strip()
    if not title:
        raise HTTPException(status_code=400, detail="标题不能为空")
    conv.title = title[:200]
    db.commit()
    db.refresh(conv)
    count = (
        db.scalar(
            select(func.count(Message.id)).where(
                Message.conversation_id == conv.id
            )
        )
        or 0
    )
    return _conversation_dict(conv, count)


@router.delete("/{conversation_id}", status_code=204, summary="删除会话")
def delete_conversation(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """删除本人会话，其消息由数据库外键级联删除。"""
    conv = _get_owned_conversation(conversation_id, current_user, db)
    db.delete(conv)
    db.commit()


@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageOut],
    summary="会话消息",
)
def list_messages(
    conversation_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """返回本人会话的全部消息，按时间正序。"""
    _get_owned_conversation(conversation_id, current_user, db)
    return db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id)
    ).all()