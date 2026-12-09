from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlalchemy import text

from app.database.connection import engine
from app.models import Base
from app.routers import auth, knowledge, user


@asynccontextmanager
async def lifespan(app: FastAPI):
    """应用启动时创建缺失的表，关闭时释放连接池。"""
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
    yield
    await engine.dispose()


app = FastAPI(title="Knowledge System API", version="0.1.0", lifespan=lifespan)


@app.get("/", tags=["health"])
async def root():
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT 1"))
        print(result)

    return {"message": "Database connected!"}


app.include_router(auth.router)
app.include_router(user.router)
app.include_router(knowledge.router)