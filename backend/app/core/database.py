import logging
from typing import AsyncGenerator
from sqlalchemy import event
from sqlalchemy.engine import Engine
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase

from app.core.config import settings

logger = logging.getLogger("database")

class Base(DeclarativeBase):
    pass

engine = create_async_engine(
    settings.async_database_url,
    echo=False,  # Set False to avoid Windows CP1252 console encoding errors with Vietnamese Unicode SQL parameters
    future=True,
    pool_pre_ping=True
)

@event.listens_for(Engine, "connect")
def add_sqlite_translate(dbapi_connection, _record):
    """Give the SQLite development/test database PostgreSQL's translate()."""
    if "sqlite" in type(dbapi_connection).__module__:
        dbapi_connection.create_function(
            "translate", 3,
            lambda value, source, target: None if value is None else value.translate(str.maketrans(source, target)),
        )

AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autocommit=False,
    autoflush=False
)

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    FastAPI dependency providing async database session.
    Yields AsyncSession and ensures proper closing after request completion.
    """
    async with AsyncSessionLocal() as session:
        try:
            yield session
        finally:
            await session.close()
