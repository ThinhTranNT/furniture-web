import asyncio
import json
import sqlite3
import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.pool import StaticPool
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.dialects.postgresql import ARRAY, JSONB
from sqlalchemy.sql.expression import BinaryExpression
from sqlalchemy.sql.operators import any_op

import app.models  # ensure models are registered
from app.core.database import Base, get_db
from app.main import app as fastapi_app

# Adapt Python list and dict to JSON strings for SQLite test database
sqlite3.register_adapter(list, lambda val: json.dumps(val))
sqlite3.register_adapter(dict, lambda val: json.dumps(val))

# Compile PostgreSQL dialects to SQLite equivalents for unit tests
@compiles(ARRAY, "sqlite")
def compile_array_sqlite(element, compiler, **kw):
    return "JSON"

@compiles(JSONB, "sqlite")
def compile_jsonb_sqlite(element, compiler, **kw):
    return "JSON"

@compiles(any_op, "sqlite")
def compile_any_op_sqlite(element, compiler, **kw):
    return compiler.process(element.clause, **kw)

# Custom compiler for '= ANY(arr)' on SQLite -> 'instr(arr, val) > 0'
@compiles(BinaryExpression, "sqlite")
def compile_binary_sqlite(binary, compiler, **kw):
    if binary.operator is any_op or getattr(binary.right, "operator", None) is any_op:
        left_sql = compiler.process(binary.left, **kw)
        right_sql = compiler.process(binary.right, **kw)
        return f"instr({left_sql}, {right_sql}) > 0"
    return compiler.visit_binary(binary, **kw)

TEST_DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture(scope="session")
async def test_engine():
    engine = create_async_engine(
        TEST_DATABASE_URL,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield engine
    await engine.dispose()

@pytest_asyncio.fixture(scope="function")
async def db_session(test_engine):
    session_maker = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session

@pytest_asyncio.fixture(scope="function")
async def client(db_session):
    async def override_get_db():
        yield db_session

    fastapi_app.dependency_overrides[get_db] = override_get_db
    transport = ASGITransport(app=fastapi_app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac
    fastapi_app.dependency_overrides.clear()
