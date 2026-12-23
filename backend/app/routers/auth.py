"""认证路由：注册 / 登录 / 当前用户。

安全设计：
- 密码 bcrypt 加盐哈希存储（自适应成本，不可逆）；
- 登录成功签发 HS256 JWT（sub=user_id，默认 7 天过期）；
- 注册时用户名查重，登录失败统一提示「用户名或密码错误」（不暴露用户是否存在）。
"""

from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..config import settings
from ..database import get_db
from ..deps import get_current_user
from ..models import User
from ..schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut

router = APIRouter(prefix="/api/auth", tags=["auth"])


def _hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def _verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode("utf-8"))
    except ValueError:
        # 存储的哈希损坏（非法格式）时按验证失败处理
        return False


def _create_token(user: User) -> str:
    expire = datetime.now(timezone.utc) + timedelta(hours=settings.jwt_expire_hours)
    payload = {"sub": str(user.id), "exp": expire}
    return jwt.encode(payload, settings.jwt_secret, algorithm="HS256")


def _user_out(user: User) -> UserOut:
    return UserOut(id=user.id, username=user.username, created_at=user.created_at)


@router.post(
    "/register", response_model=TokenResponse, status_code=201, summary="用户注册"
)
def register(payload: RegisterRequest, db: Session = Depends(get_db)):
    """注册新用户，成功直接返回 token（免二次登录）。"""
    username = payload.username.strip()
    if db.scalar(select(User).where(User.username == username)) is not None:
        raise HTTPException(status_code=400, detail="用户名已存在，请换一个或直接登录")

    user = User(username=username, password_hash=_hash_password(payload.password))
    db.add(user)
    db.commit()
    db.refresh(user)
    return TokenResponse(access_token=_create_token(user), user=_user_out(user))


@router.post("/login", response_model=TokenResponse, summary="用户登录")
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    """用户名 + 密码登录，返回 JWT。"""
    user = db.scalar(select(User).where(User.username == payload.username.strip()))
    if user is None or not _verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="用户名或密码错误")
    return TokenResponse(access_token=_create_token(user), user=_user_out(user))


@router.get("/me", response_model=UserOut, summary="当前用户信息")
def me(current_user: User = Depends(get_current_user)):
    """校验 token 并返回当前登录用户（前端启动时验证本地 token 用）。"""
    return _user_out(current_user)