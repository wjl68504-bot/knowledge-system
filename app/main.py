from fastapi import FastAPI
from sqlalchemy import text

from app.database.connection import engine
from app.models import Base
from app.routers import user, knowledge

app = FastAPI()


@app.on_event("startup")
async def create_tables():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


@app.get("/")
async def root():
    async with engine.begin() as conn:
        result = await conn.execute(text("SELECT 1"))
        print(result)

    return {"message": "Database connected!"}


app.include_router(user.router)
app.include_router(knowledge.router)