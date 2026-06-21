"""
Database layer — async SQLAlchemy over SQLite (default) or Postgres.

Models are intentionally minimal and portable: the same ORM runs on
sqlite+aiosqlite with zero infra, or on postgresql+asyncpg by changing
DATABASE_URL. Audit rows carry a SHA-256 checksum over their canonical content
for tamper-evident integrity (the same property the Postgres design enforced
with CREATE RULE).
"""
from __future__ import annotations

import datetime as _dt
from collections.abc import AsyncGenerator

from sqlalchemy import String, Text, Float, DateTime, JSON
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

from settings import settings


def _utcnow() -> _dt.datetime:
    return _dt.datetime.now(_dt.timezone.utc)


class Base(DeclarativeBase):
    pass


class User(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    email: Mapped[str] = mapped_column(String(255), unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String(255), default="")
    password_hash: Mapped[str] = mapped_column(String(255))
    role: Mapped[str] = mapped_column(String(32), default="citizen")
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Citizen(Base):
    __tablename__ = "citizens"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    owner_user_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    profile: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)
    updated_at: Mapped[_dt.datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow
    )


class AuditRecord(Base):
    __tablename__ = "audit_records"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    citizen_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    program_code: Mapped[str] = mapped_column(String(32), index=True)
    verdict: Mapped[str] = mapped_column(String(32))
    confidence: Mapped[float] = mapped_column(Float)
    payload: Mapped[dict] = mapped_column(JSON)
    checksum: Mapped[str] = mapped_column(String(64))
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


class Escalation(Base):
    __tablename__ = "escalations"

    id: Mapped[str] = mapped_column(String(64), primary_key=True)
    citizen_id: Mapped[str | None] = mapped_column(String(64), index=True, nullable=True)
    program_code: Mapped[str] = mapped_column(String(32))
    tier: Mapped[str] = mapped_column(String(32))
    priority: Mapped[str] = mapped_column(String(32))
    sla_hours: Mapped[int] = mapped_column(Float, default=24)
    rationale: Mapped[str] = mapped_column(Text, default="")
    status: Mapped[str] = mapped_column(String(32), default="open")
    payload: Mapped[dict] = mapped_column(JSON, default=dict)
    created_at: Mapped[_dt.datetime] = mapped_column(DateTime(timezone=True), default=_utcnow)


def _normalize_db_url(url: str) -> str:
    """
    Render/Heroku hand out 'postgres://' or 'postgresql://' URLs, but SQLAlchemy
    async needs the asyncpg driver. Normalize so the same URL works everywhere.
    """
    if url.startswith("postgres://"):
        url = "postgresql+asyncpg://" + url[len("postgres://"):]
    elif url.startswith("postgresql://"):
        url = "postgresql+asyncpg://" + url[len("postgresql://"):]
    # Strip libpq-style sslmode param asyncpg doesn't accept as a query arg.
    if "+asyncpg" in url and "sslmode=" in url:
        import re

        url = re.sub(r"[?&]sslmode=[^&]+", "", url)
    return url


DATABASE_URL = _normalize_db_url(settings.database_url)

engine = create_async_engine(DATABASE_URL, echo=False, future=True, pool_pre_ping=True)
SessionLocal = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def init_db(retries: int = 5, delay: float = 2.0) -> None:
    """Create tables. Retries briefly so a not-yet-ready Postgres (common on a
    fresh Render deploy) doesn't crash startup."""
    import asyncio

    last: Exception | None = None
    for attempt in range(1, retries + 1):
        try:
            async with engine.begin() as conn:
                await conn.run_sync(Base.metadata.create_all)
            return
        except Exception as exc:  # pragma: no cover
            last = exc
            if attempt < retries:
                await asyncio.sleep(delay)
    if last:
        raise last


async def get_session() -> AsyncGenerator[AsyncSession, None]:
    async with SessionLocal() as session:
        yield session
