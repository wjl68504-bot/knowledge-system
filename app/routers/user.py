from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models import User
from app.routers.auth import get_current_user
from app.schemas import UserOut, UserPage, UserUpdate

# 路由级依赖：这个文件里所有接口都必须先通过 get_current_user（即必须带 token）
router = APIRouter(dependencies=[Depends(get_current_user)], tags=["用户"])


@router.get("/users", response_model=UserPage)
async def get_users(
        page: int = Query(1, ge=1, description="页码，从1开始"),
        page_size: int = Query(10, ge=1, le=100, description="每页条数，最多100"),
        db: AsyncSession = Depends(get_db)):

    total = (await db.execute(select(func.count(User.id)))).scalar()

    users = (await db.execute(
        select(User).offset((page - 1) * page_size).limit(page_size)
    )).scalars().all()

    return {"total": total, "page": page, "page_size": page_size, "items": users}


# 注意：/user/me 必须写在 /user/{user_id} 之前，否则 "me" 会被当成 user_id 匹配走
@router.get("/user/me", response_model=UserOut)
async def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.get("/user/{user_id}", response_model=UserOut)
async def get_user(user_id: int, db: AsyncSession = Depends(get_db)):
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/user/{user_id}", response_model=UserOut)
async def update_user(
        user_id: int,
        data: UserUpdate,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):

    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only update your own profile")

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    user.username = data.username
    await db.commit()
    return user


@router.delete("/user/{user_id}")
async def delete_user(
        user_id: int,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):

    if user_id != current_user.id:
        raise HTTPException(status_code=403, detail="You can only delete your own account")

    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")

    await db.delete(user)
    await db.commit()
    return {"message": "User deleted"}