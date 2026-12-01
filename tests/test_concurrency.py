import asyncio
from decimal import Decimal
import pytest
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import Wallet, Transfer, LedgerEntry
from tests.test_api import post

pytestmark=pytest.mark.concurrency

async def test_concurrent_transfers_require_postgres(client, accounts):
    responses=await asyncio.gather(post(client,accounts,key='first',amount='80'),post(client,accounts,key='second',amount='80'))
    assert sorted(r.status_code for r in responses)==[201,409], [r.text for r in responses]
    async with SessionLocal() as db:
        a,b=[await db.get(Wallet,w.id) for w in accounts['wallets']]
        assert (a.balance,b.balance)==(Decimal('20'),Decimal('80'))
        assert await db.scalar(select(func.count()).select_from(Transfer))==1
        assert await db.scalar(select(func.count()).select_from(LedgerEntry))==2

async def test_concurrent_idempotency(client, accounts):
    a,b=await asyncio.gather(post(client,accounts),post(client,accounts))
    assert a.status_code==b.status_code==201, (a.text,b.text)
    assert a.json()['id']==b.json()['id']
    async with SessionLocal() as db:
        assert await db.scalar(select(func.count()).select_from(Transfer))==1
        assert (await db.get(Wallet,accounts['wallets'][0].id)).balance==Decimal('75')
