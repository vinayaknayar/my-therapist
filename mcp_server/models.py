from sqlmodel import SQLModel, Field
from typing import Optional, Any
from datetime import datetime, timezone
from sqlalchemy import Column

try:
    from pgvector.sqlalchemy import Vector
    _VECTOR_COL = lambda: Column(Vector(768), nullable=True)
except ImportError:
    Vector = None
    _VECTOR_COL = lambda: Column(nullable=True)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    email: str
    hashed_password: str


class Task(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int
    title: str
    description: Optional[str] = None


class Message(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    role: str
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))


class Reminder(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    message: str
    run_at: datetime
    delivered: bool = False


class JournalEntry(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    content: str
    created_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    embedding: Optional[Any] = Field(default=None, sa_column=_VECTOR_COL())


class UserPreference(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True, unique=True)
    timezone: str = Field(default="UTC")


class DailyCheckin(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: int = Field(index=True)
    date: str  # YYYY-MM-DD in user's local timezone
