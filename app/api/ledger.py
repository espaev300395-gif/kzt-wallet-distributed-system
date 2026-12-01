from fastapi import APIRouter, Depends
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import LedgerAccount, LedgerEntry, User, Wallet
from app.schemas import LedgerEntryOut
from app.security import current_user

router = APIRouter(prefix="/ledger", tags=["ledger"])


@router.get("/entries", response_model=list[LedgerEntryOut])
async def entries(user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    result = await db.scalars(
        select(LedgerEntry)
        .join(LedgerAccount, LedgerAccount.id == LedgerEntry.account_id)
        .join(Wallet, Wallet.id == LedgerAccount.wallet_id)
        .where(Wallet.owner_id == user.id)
        .order_by(desc(LedgerEntry.created_at))
        .limit(100)
    )
    return list(result)
