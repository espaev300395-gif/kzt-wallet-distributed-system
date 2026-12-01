"""Integration tests use an explicitly isolated PostgreSQL database, never the demo DB."""
import os
import subprocess
from decimal import Decimal
from unittest.mock import AsyncMock
import pytest
import pytest_asyncio
from httpx import ASGITransport, AsyncClient
from sqlalchemy import text
from app.db import engine, SessionLocal
from app.main import app
from app.models import User, Wallet, LedgerAccount
from app.security import hash_password, create_access_token

@pytest.fixture(scope='session')
def migrated_database():
    from sqlalchemy.engine import make_url
    url = os.getenv('TEST_DATABASE_URL')
    if not url:
        pytest.skip('Use compose.test.yml to run real PostgreSQL tests')
    sync = make_url(url)
    async_url = engine.url
    if sync.database != 'wallet_test' or async_url.database != 'wallet_test' or (sync.host, sync.port, sync.username) != (async_url.host, async_url.port, async_url.username):
        pytest.fail('Refusing to reset a non-isolated or mismatched database')
    subprocess.run(['alembic', 'upgrade', 'head'], env={**os.environ, 'DATABASE_URL':url}, check=True)

@pytest_asyncio.fixture
async def client(migrated_database, monkeypatch):
    # Rate limiter is controlled here; its behavior is tested independently.
    monkeypatch.setattr('app.main.redis_increment', AsyncMock(return_value=None))
    async with engine.begin() as conn:
        await conn.execute(text('TRUNCATE users, wallets, ledger_accounts, transfers, ledger_entries, idempotency_records, refresh_tokens, audit_logs CASCADE'))
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url='http://test') as c:
            yield c
    finally:
        await engine.dispose()

@pytest_asyncio.fixture
async def accounts(client):
    async with SessionLocal() as db:
        users = [User(email=f'{role}{i}@example.com', password_hash=hash_password('Password123!'), role=role) for i,role in enumerate(['user','user','admin'])]
        db.add_all(users)
        await db.flush()
        wallets = [Wallet(owner_id=u.id, currency='KZT', balance=Decimal('100.00') if i==0 else Decimal('0.00')) for i,u in enumerate(users[:2])]
        db.add_all(wallets)
        await db.flush()
        db.add_all([LedgerAccount(wallet_id=w.id, code=f'wallet:{w.id}') for w in wallets])
        await db.commit()
        return {'users': users, 'wallets':wallets, 'headers':[{'Authorization':f'Bearer {create_access_token(u)}'} for u in users]}
