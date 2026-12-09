from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = 'users'

    id: Mapped[int] = mapped_column(primary_key=True)
    username: Mapped[str] = mapped_column(String(50))
    password_hash: Mapped[str] = mapped_column(String(255), comment="密码哈希")
    knowledge_list: Mapped[list["Knowledge"]] = relationship(back_populates="owner")


class Knowledge(Base):
    __tablename__ = 'knowledge'

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200), comment="标题")
    content: Mapped[str] = mapped_column(Text, comment="内容")
    user_id: Mapped[int] = mapped_column(ForeignKey("users.id"), comment="所属用户")
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), comment="创建时间")

    owner: Mapped["User"] = relationship(back_populates="knowledge_list")