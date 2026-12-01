from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import LedgerAccount, LedgerEntry, User, Wallet
from app.schemas import BalanceOut, LedgerEntryOut, Page, WalletCreate, WalletOut
from app.security import current_user, require_roles
from app.services.ledger import create_wallet, write_audit

router = APIRouter(prefix="/wallets", tags=["wallets"])

@router.post("", response_model=WalletOut, status_code=201)
async def add_wallet(data: WalletCreate, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return await create_wallet(db, user, data.currency)

@router.get("/me", response_model=list[WalletOut])
async def my_wallets(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    return list(await db.scalars(select(Wallet).where(Wallet.owner_id == user.id).order_by(Wallet.created_at)))

@router.get("/{wallet_id}", response_model=WalletOut)
async def wallet_detail(wallet_id: UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    wallet = await db.scalar(select(Wallet).where(Wallet.id == wallet_id, Wallet.owner_id == user.id))
    if not wallet: raise HTTPException(404, "Wallet not found")
    return wallet

@router.get("/{wallet_id}/balance", response_model=BalanceOut)
async def wallet_balance(wallet_id: UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    wallet = await db.scalar(select(Wallet).where(Wallet.id == wallet_id, Wallet.owner_id == user.id))
    if not wallet: raise HTTPException(404, "Wallet not found")
    return BalanceOut(wallet_id=wallet.id, currency=wallet.currency, balance=wallet.balance)

@router.get("/{wallet_id}/transactions", response_model=Page)
async def wallet_transactions(wallet_id: UUID, direction: str | None = Query(None, pattern="^(debit|credit)$"), limit: int = Query(50, ge=1, le=100), offset: int = Query(0, ge=0), user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    wallet = await db.scalar(select(Wallet).where(Wallet.id == wallet_id, Wallet.owner_id == user.id))
    if not wallet: raise HTTPException(404, "Wallet not found")
    query = select(LedgerEntry).join(LedgerAccount, LedgerAccount.id == LedgerEntry.account_id).where(LedgerAccount.wallet_id == wallet.id)
    if direction: query = query.where(LedgerEntry.direction == direction)
    total = await db.scalar(select(func.count()).select_from(query.subquery()))
    items = list(await db.scalars(query.order_by(LedgerEntry.created_at.desc()).offset(offset).limit(limit)))
    return Page(items=[LedgerEntryOut.model_validate(x) for x in items], total=total or 0, limit=limit, offset=offset)

@router.patch("/{wallet_id}/freeze", response_model=WalletOut)
async def freeze_wallet(wallet_id: UUID, admin: User = Depends(require_roles("admin")), db: AsyncSession = Depends(get_db)):
    wallet = await db.get(Wallet, wallet_id)
    if not wallet: raise HTTPException(404, "Wallet not found")
    wallet.is_frozen = True
    await write_audit(db, admin, "wallet.frozen", "wallet", wallet.id)
    await db.commit(); await db.refresh(wallet); return wallet

@router.patch("/{wallet_id}/unfreeze", response_model=WalletOut)
async def unfreeze_wallet(wallet_id: UUID, admin: User = Depends(require_roles("admin")), db: AsyncSession = Depends(get_db)):
    wallet = await db.get(Wallet, wallet_id)
    if not wallet: raise HTTPException(404, "Wallet not found")
    wallet.is_frozen = False
    await write_audit(db, admin, "wallet.unfrozen", "wallet", wallet.id)
    await db.commit(); await db.refresh(wallet); return wallet
