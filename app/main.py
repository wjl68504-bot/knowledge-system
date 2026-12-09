from fastapi import FastAPI, Depends, HTTPException,Query
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text,select,func
from app.database.connection import engine,get_db
from app.models import Base,User
from app.schemas import UserCreate,UserOut,UserPage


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

@app.post("/user", response_model=UserOut)
async def create_user(user: UserCreate, db: AsyncSession = Depends(get_db)):
    new_user = User(username=user.username)
    db.add(new_user)
    await db.commit()
    await db.refresh(new_user)
    return {"id":new_user.id,"username":new_user.username}

@app.get("/users", response_model=UserPage)
async def get_users(
        page:int=Query(1, ge=1, description="页码，从1开始"),
        page_size:int=Query(10, ge=1, le=100, description="每页条数，最多100"),
        db: AsyncSession = Depends(get_db)):

    total_result = await db.execute(select(func.count(User.id)))
    total = total_result.scalar()

    offset = (page-1)*page_size
    results = await db.execute(select(User).offset(offset).limit(page_size))
    users = results.scalars().all()

    return {
        "total": total,
        "page": page,
        "page_size": page_size,
        "items": users,
    }

@app.get("/user/{user_id}", response_model=UserOut)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user=result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user
@app.delete("/user/{user_id}")
async def delete_user(user_id: int, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user=result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    await db.delete(user)
    await db.commit()
    return {"message":"User deleted"}

@app.put("/user/{user_id}", response_model=UserOut)
async def update_user(user_id: int, user_data: UserCreate, db: AsyncSession = Depends(get_db)):
    result = await db.execute(select(User).where(User.id == user_id))
    user=result.scalar_one_or_none()
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    user.username = user_data.username
    await db.commit()
    return user