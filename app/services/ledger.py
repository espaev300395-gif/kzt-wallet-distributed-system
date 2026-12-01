import hashlib
import json
from decimal import Decimal
from uuid import UUID
from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
from app.models import AuditLog, IdempotencyRecord, LedgerAccount, LedgerEntry, Transfer, User, Wallet
from app.schemas import TransferCreate


async def write_audit(db: AsyncSession, actor: User | None, action: str, entity_type: str, entity_id: UUID | None = None, details: str | None = None):
    db.add(AuditLog(actor_user_id=actor.id if actor else None, action=action, entity_type=entity_type, entity_id=entity_id, details=details))


async def create_wallet(db: AsyncSession, user: User, currency: str) -> Wallet:
    wallet = Wallet(owner_id=user.id, currency=currency)
    db.add(wallet)
    await db.flush()
    db.add(LedgerAccount(wallet_id=wallet.id, code=f"wallet:{wallet.id}"))
    await write_audit(db, user, "wallet.created", "wallet", wallet.id)
    await db.commit()
    await db.refresh(wallet)
    return wallet


async def transfer_funds(db: AsyncSession, user: User, data: TransferCreate, idempotency_key: str | None) -> Transfer:
    payload = data.model_dump(mode="json")
    request_hash = hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest()
    try:
        record = None
        if idempotency_key:
            record = IdempotencyRecord(user_id=user.id, key=idempotency_key, request_hash=request_hash)
            try:
                async with db.begin_nested():
                    db.add(record)
                    await db.flush()
            except IntegrityError:
                record = await db.scalar(select(IdempotencyRecord).where(IdempotencyRecord.user_id == user.id, IdempotencyRecord.key == idempotency_key).with_for_update())
                if not record or record.request_hash != request_hash:
                    raise HTTPException(409, "Idempotency key was reused with a different request")
                if record.response_json:
                    previous = await db.get(Transfer, UUID(json.loads(record.response_json)["id"]))
                    await db.commit()
                    return previous
                raise HTTPException(409, "Request with this idempotency key is in progress")
        wallets = await db.scalars(select(Wallet).where(Wallet.id.in_([data.sender_wallet_id, data.receiver_wallet_id])).order_by(Wallet.id).with_for_update())
        locked = {w.id: w for w in wallets}
        sender, receiver = locked.get(data.sender_wallet_id), locked.get(data.receiver_wallet_id)
        if not sender or not receiver or sender.owner_id != user.id:
            raise HTTPException(404, "Wallet not found")
        if sender.id == receiver.id or sender.currency != data.currency or receiver.currency != data.currency:
            raise HTTPException(400, "Invalid wallet pair")
        if sender.is_frozen or receiver.is_frozen:
            raise HTTPException(423, "Wallet is frozen")
        if sender.balance < data.amount:
            raise HTTPException(409, "Insufficient funds")
        sender.balance -= data.amount
        sender.version += 1
        receiver.balance += data.amount
        receiver.version += 1
        transfer = Transfer(sender_wallet_id=sender.id, receiver_wallet_id=receiver.id, amount=data.amount, currency=data.currency, description=data.description)
        db.add(transfer)
        await db.flush()
        accounts = await db.scalars(select(LedgerAccount).where(LedgerAccount.wallet_id.in_([sender.id, receiver.id])))
        account_map = {a.wallet_id: a for a in accounts}
        db.add_all([LedgerEntry(transfer_id=transfer.id, account_id=account_map[sender.id].id, direction="debit", amount=data.amount, currency=data.currency), LedgerEntry(transfer_id=transfer.id, account_id=account_map[receiver.id].id, direction="credit", amount=data.amount, currency=data.currency)])
        await write_audit(db, user, "transfer.posted", "transfer", transfer.id)
        if record:
            record.response_json = json.dumps({"id": str(transfer.id)})
            record.status_code = 201
        await db.commit()
        await db.refresh(transfer)
        return transfer
    except HTTPException:
        await db.rollback()
        raise
    except IntegrityError:
        await db.rollback()
        raise HTTPException(409, "Concurrent idempotency conflict")
    except Exception:
        await db.rollback()
        raise
