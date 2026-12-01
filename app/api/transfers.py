from uuid import UUID
from fastapi import APIRouter, Depends, Header, HTTPException
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from app.db import get_db
from app.models import Transfer, User, Wallet
from app.schemas import TransferCreate, TransferOut
from app.security import current_user
from app.services.ledger import transfer_funds

router = APIRouter(prefix="/transfers", tags=["transfers"])

@router.post("", response_model=TransferOut, status_code=201)
async def create_transfer(data: TransferCreate, idempotency_key: str | None = Header(default=None, alias="Idempotency-Key"), user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    if idempotency_key is None or not idempotency_key.strip() or len(idempotency_key) > 255:
        raise HTTPException(400, "Idempotency-Key header is required")
    return await transfer_funds(db, user, data, idempotency_key)

@router.get("/{transfer_id}", response_model=TransferOut)
async def transfer_detail(transfer_id: UUID, user: User = Depends(current_user), db: AsyncSession = Depends(get_db)):
    owned = select(Wallet.id).where(Wallet.owner_id == user.id)
    transfer = await db.scalar(select(Transfer).where(Transfer.id == transfer_id, or_(Transfer.sender_wallet_id.in_(owned), Transfer.receiver_wallet_id.in_(owned))))
    if not transfer:
        raise HTTPException(404, "Transfer not found")
    return transfer
