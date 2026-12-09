import os
import uuid

import httpx
import pytest_asyncio
from dotenv import load_dotenv
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

load_dotenv()

# 关键：必须在导入 app 之前改掉数据库名，让连接指向测试库
TEST_DB = "knowledge_system_test"
os.environ["DB_NAME"] = TEST_DB

from app.database.connection import get_db  # noqa: E402
from app.main import app  # noqa: E402
from app.models import Base  # noqa: E402

_base_url = (
    f"mysql+aiomysql://{os.getenv('DB_USER')}:{os.getenv('DB_PASSWORD')}"
    f"@{os.getenv('DB_HOST')}:{os.getenv('DB_PORT')}"
)
TEST_URL = f"{_base_url}/{TEST_DB}"

# NullPool：每次用完就断开，避免连接被跨事件循环复用导致的 "Event loop is closed"
test_engine = create_async_engine(TEST_URL, poolclass=NullPool, echo=False)
TestSession = async_sessionmaker(bind=test_engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSession() as session:
        yield session


@pytest_asyncio.fixture(scope="session", autouse=True)
async def prepare_database():
    """建测试库 + 建表，整个会话只做一次。"""
    admin = create_async_engine(_base_url, isolation_level="AUTOCOMMIT", poolclass=NullPool)
    async with admin.connect() as conn:
        await conn.execute(text(f"CREATE DATABASE IF NOT EXISTS {TEST_DB} CHARACTER SET utf8mb4"))
    await admin.dispose()

    async with test_engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)

    app.dependency_overrides[get_db] = override_get_db
    yield
    app.dependency_overrides.pop(get_db, None)
    await test_engine.dispose()


@pytest_asyncio.fixture(autouse=True)
async def clean_tables():
    """每个用例前清空数据，用例之间互不影响。"""
    async with test_engine.begin() as conn:
        await conn.execute(text("DELETE FROM knowledge"))
        await conn.execute(text("DELETE FROM users"))
    yield


@pytest_asyncio.fixture
async def client():
    transport = httpx.ASGITransport(app=app)
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest_asyncio.fixture
async def make_auth(client):
    """注册并登录一个随机用户，返回 Authorization 请求头。"""

    async def _make(username: str | None = None) -> dict[str, str]:
        username = username or f"user_{uuid.uuid4().hex[:8]}"
        r = await client.post("/auth/register", json={"username": username, "password": "123456"})
        assert r.status_code == 201, r.text
        r = await client.post("/auth/login", json={"username": username, "password": "123456"})
        assert r.status_code == 200, r.text
        return {"Authorization": f"Bearer {r.json()['access_token']}"}

    return _make