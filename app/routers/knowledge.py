from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models import Knowledge, User
from app.schemas import KnowledgeCreate, KnowledgeOut, KnowledgePage

router = APIRouter()


async def get_user_or_404(user_id: int, db: AsyncSession) -> User:
    """按主键查用户，查不到就 404。"""
    user = await db.get(User, user_id)
    if user is None:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.post("/users/{user_id}/knowledge", response_model=KnowledgeOut, status_code=201)
async def create_knowledge(
        user_id: int,
        data: KnowledgeCreate,
        db: AsyncSession = Depends(get_db)):

    await get_user_or_404(user_id, db)

    item = Knowledge(title=data.title, content=data.content, user_id=user_id)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/users/{user_id}/knowledge", response_model=KnowledgePage)
async def list_knowledge(
        user_id: int,
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页条数"),
        db: AsyncSession = Depends(get_db)):

    await get_user_or_404(user_id, db)

    total = (await db.execute(
        select(func.count(Knowledge.id)).where(Knowledge.user_id == user_id)
    )).scalar()

    items = (await db.execute(
        select(Knowledge)
        .where(Knowledge.user_id == user_id)
        .order_by(Knowledge.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )).scalars().all()

    return {"total": total, "page": page, "page_size": page_size, "items": items}