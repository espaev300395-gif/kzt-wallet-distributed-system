from uuid import UUID
from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import AuditLog, User, Wallet
from app.schemas import AuditLogOut, Page, UserOut, WalletOut
from app.security import require_roles

router = APIRouter(prefix="/admin", tags=["admin"], dependencies=[Depends(require_roles("admin"))])

@router.get("/users", response_model=Page)
async def list_users(limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db)):
    total = await db.scalar(select(func.count()).select_from(User))
    items = list(await db.scalars(select(User).order_by(User.created_at.desc()).offset(offset).limit(limit)))
    return Page(items=[UserOut.model_validate(x) for x in items], total=total or 0, limit=limit, offset=offset)

@router.get("/wallets", response_model=Page)
async def list_wallets(owner_id: UUID | None = None, frozen: bool | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db)):
    query = select(Wallet)
    count_query = select(func.count()).select_from(Wallet)
    if owner_id:
        query = query.where(Wallet.owner_id == owner_id); count_query = count_query.where(Wallet.owner_id == owner_id)
    if frozen is not None:
        query = query.where(Wallet.is_frozen == frozen); count_query = count_query.where(Wallet.is_frozen == frozen)
    total = await db.scalar(count_query)
    items = list(await db.scalars(query.order_by(Wallet.created_at.desc()).offset(offset).limit(limit)))
    return Page(items=[WalletOut.model_validate(x) for x in items], total=total or 0, limit=limit, offset=offset)

@router.get("/audit-logs", response_model=Page)
async def audit_logs(action: str | None = None, limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), db: AsyncSession = Depends(get_db)):
    query = select(AuditLog); count_query = select(func.count()).select_from(AuditLog)
    if action:
        query = query.where(AuditLog.action == action); count_query = count_query.where(AuditLog.action == action)
    total = await db.scalar(count_query)
    items = list(await db.scalars(query.order_by(AuditLog.created_at.desc()).offset(offset).limit(limit)))
    return Page(items=[AuditLogOut.model_validate(x) for x in items], total=total or 0, limit=limit, offset=offset)
