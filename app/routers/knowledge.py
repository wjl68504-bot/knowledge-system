from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.connection import get_db
from app.models import Knowledge, User
from app.routers.auth import get_current_user
from app.schemas import KnowledgeCreate, KnowledgeOut, KnowledgePage

router = APIRouter(tags=["知识条目"])


def _like_pattern(keyword: str) -> str:
    """把用户输入转成 LIKE 模式，转义 % 和 _，避免被当成通配符。"""
    escaped = keyword.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return f"%{escaped}%"


async def get_own_item_or_404(item_id: int, current_user: User, db: AsyncSession) -> Knowledge:
    """只返回属于当前用户的条目；不存在或不属于他，一律 404（不泄露资源是否存在）。"""
    item = await db.get(Knowledge, item_id)
    if item is None or item.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Knowledge not found")
    return item


@router.post("/knowledge", response_model=KnowledgeOut, status_code=201)
async def create_knowledge(
        data: KnowledgeCreate,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    item = Knowledge(title=data.title, content=data.content, user_id=current_user.id)
    db.add(item)
    await db.commit()
    await db.refresh(item)
    return item


@router.get("/knowledge", response_model=KnowledgePage)
async def list_knowledge(
        page: int = Query(1, ge=1, description="页码"),
        page_size: int = Query(10, ge=1, le=100, description="每页条数"),
        keyword: str | None = Query(None, max_length=100, description="按标题或内容模糊搜索"),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):

    conditions = [Knowledge.user_id == current_user.id]
    if keyword:
        pattern = _like_pattern(keyword)
        conditions.append(or_(
            Knowledge.title.like(pattern, escape="\\"),
            Knowledge.content.like(pattern, escape="\\"),
        ))

    total = (await db.execute(
        select(func.count(Knowledge.id)).where(*conditions)
    )).scalar()

    items = (await db.execute(
        select(Knowledge)
        .where(*conditions)
        .order_by(Knowledge.id.desc())
        .offset((page - 1) * page_size)
        .limit(page_size)
    )).scalars().all()

    return {"total": total, "page": page, "page_size": page_size, "items": items}


@router.get("/knowledge/{item_id}", response_model=KnowledgeOut)
async def get_knowledge(
        item_id: int,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    return await get_own_item_or_404(item_id, current_user, db)


@router.put("/knowledge/{item_id}", response_model=KnowledgeOut)
async def update_knowledge(
        item_id: int,
        data: KnowledgeCreate,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    item = await get_own_item_or_404(item_id, current_user, db)
    item.title = data.title
    item.content = data.content
    await db.commit()
    return item


@router.delete("/knowledge/{item_id}")
async def delete_knowledge(
        item_id: int,
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db)):
    item = await get_own_item_or_404(item_id, current_user, db)
    await db.delete(item)
    await db.commit()
    return {"message": "Knowledge deleted"}