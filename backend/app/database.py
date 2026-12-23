"""数据库引擎与会话管理（SQLAlchemy 2.0）。"""

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import settings

engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,  # 取连接前探测，自动剔除被 MySQL 断开的死连接
    pool_recycle=3600,   # 1 小时回收连接，防止超过 wait_timeout
    echo=False,
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """ORM 声明基类。"""


def get_db():
    """FastAPI 依赖：每个请求提供一个数据库会话，请求结束自动关闭。"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()