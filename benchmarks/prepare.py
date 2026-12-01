"""Create synthetic funded wallet pairs only in the isolated benchmark stack."""
import asyncio
import json
import sys
from decimal import Decimal
from pathlib import Path
from uuid import uuid4
from app.db import SessionLocal, engine
from app.models import User, Wallet, LedgerAccount
from app.security import hash_password

PASSWORD = 'BenchmarkOnly123!'
INITIAL = Decimal('100000.00')

async def main():
    if len(sys.argv) != 3 or sys.argv[1] != '--isolated-benchmark':
        raise SystemExit('Usage: python -m benchmarks.prepare --isolated-benchmark 100')
    if engine.url.database != "wallet_benchmark":
        raise SystemExit("Refusing to seed a non-benchmark database")
    count = int(sys.argv[2])
    if not 1 <= count <= 500:
        raise SystemExit('Expected 1–500 wallet pairs')
    run = uuid4().hex
    hashed = hash_password(PASSWORD)
    pairs = []
    async with SessionLocal() as db:
        for i in range(count):
            pair = []
            for side in ('a', 'b'):
                user = User(email=f'bench-{run}-{i}-{side}@example.com', password_hash=hashed)
                db.add(user)
                await db.flush()
                wallet = Wallet(owner_id=user.id, currency='KZT', balance=INITIAL)
                db.add(wallet)
                await db.flush()
                db.add(LedgerAccount(wallet_id=wallet.id, code=f'wallet:{wallet.id}'))
                pair.append({'email':user.email, 'wallet_id':str(wallet.id)})
            pairs.append(pair)
        await db.commit()
    path = Path('benchmarks/results/accounts.json')
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({'run':run, 'initial_balance':str(INITIAL), 'pairs':pairs}, indent=2), encoding='utf-8')
    print(f'Created {count} synthetic wallet pairs; manifest: {path}')
    await engine.dispose()

if __name__ == '__main__':
    asyncio.run(main())
