"""会话管理路由：列表 / 创建 / 删除 / 消息查询。"""

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Conversation, Message
from ..schemas import ConversationCreate, ConversationOut, MessageOut

router = APIRouter(prefix="/api/conversations", tags=["conversations"])


def _conversation_dict(conv: Conversation, message_count: int) -> dict:
    return {
        "id": conv.id,
        "title": conv.title,
        "created_at": conv.created_at,
        "updated_at": conv.updated_at,
        "message_count": message_count,
    }


@router.get("", response_model=list[ConversationOut], summary="会话列表")
def list_conversations(db: Session = Depends(get_db)):
    """返回全部会话（含消息数），按最近活跃时间倒序。"""
    stmt = (
        select(Conversation, func.count(Message.id).label("message_count"))
        .outerjoin(Message, Message.conversation_id == Conversation.id)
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
    payload: ConversationCreate | None = None, db: Session = Depends(get_db)
):
    """创建新会话；可指定标题，缺省为「新会话」。"""
    title = "新会话"
    if payload is not None and payload.title and payload.title.strip():
        title = payload.title.strip()[:200]

    conv = Conversation(title=title)
    db.add(conv)
    db.commit()
    db.refresh(conv)
    return _conversation_dict(conv, 0)


@router.delete("/{conversation_id}", status_code=204, summary="删除会话")
def delete_conversation(conversation_id: int, db: Session = Depends(get_db)):
    """删除会话，其消息由数据库外键级联删除。"""
    conv = db.get(Conversation, conversation_id)
    if conv is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    db.delete(conv)
    db.commit()


@router.get(
    "/{conversation_id}/messages",
    response_model=list[MessageOut],
    summary="会话消息",
)
def list_messages(conversation_id: int, db: Session = Depends(get_db)):
    """返回指定会话的全部消息，按时间正序。"""
    if db.get(Conversation, conversation_id) is None:
        raise HTTPException(status_code=404, detail="会话不存在")
    return db.scalars(
        select(Message)
        .where(Message.conversation_id == conversation_id)
        .order_by(Message.id)
    ).all()