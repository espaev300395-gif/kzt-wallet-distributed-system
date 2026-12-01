"""Verify financial invariants for the current synthetic benchmark cohort."""
import asyncio
import json
from decimal import Decimal
from pathlib import Path
from uuid import UUID
from sqlalchemy import select, func, or_
from app.db import SessionLocal, engine
from app.models import Wallet, Transfer, LedgerEntry, LedgerAccount, IdempotencyRecord

async def main():
    if engine.url.database != 'wallet_benchmark':
        raise SystemExit('Refusing non-benchmark database')
    manifest = json.loads(Path('benchmarks/results/accounts.json').read_text(encoding='utf-8'))
    ids = [UUID(a['wallet_id']) for pair in manifest['pairs'] for a in pair]
    initial = Decimal(manifest['initial_balance'])
    expected = dict.fromkeys(ids, initial)
    violations = []
    async with SessionLocal() as db:
        wallets = list(await db.scalars(select(Wallet).where(Wallet.id.in_(ids))))
        transfers = list(await db.scalars(select(Transfer).where(or_(Transfer.sender_wallet_id.in_(ids), Transfer.receiver_wallet_id.in_(ids)))))
        for t in transfers:
            if t.sender_wallet_id not in expected or t.receiver_wallet_id not in expected or t.status != 'posted':
                violations.append(f'Unexpected transfer {t.id}'); continue
            expected[t.sender_wallet_id] -= t.amount
            expected[t.receiver_wallet_id] += t.amount
        rows = (await db.execute(select(LedgerEntry.transfer_id, LedgerAccount.wallet_id, LedgerEntry.direction, LedgerEntry.amount, LedgerEntry.currency).join(LedgerAccount).join(Transfer, Transfer.id == LedgerEntry.transfer_id).where(or_(Transfer.sender_wallet_id.in_(ids), Transfer.receiver_wallet_id.in_(ids))))).all()
        by_transfer = {}
        for tid, wid, direction, amount, currency in rows:
            by_transfer.setdefault(tid, []).append((wid,direction,amount,currency))
        for t in transfers:
            target = {(t.sender_wallet_id,'debit',t.amount,t.currency),(t.receiver_wallet_id,'credit',t.amount,t.currency)}
            actual = by_transfer.get(t.id, [])
            if len(actual)!=2 or set(actual)!=target:
                violations.append(f'Unbalanced ledger {t.id}')
        if len(wallets) != len(ids): violations.append('Missing wallets')
        for w in wallets:
            if w.balance < 0 or w.balance != expected[w.id]: violations.append(f'Incorrect balance {w.id}')
        total = sum((w.balance for w in wallets), Decimal(0))
        if total != initial*len(ids): violations.append('Total balance changed')
    result = {'run':manifest['run'],'wallets':len(wallets),'posted_transfers':len(transfers),'ledger_entries':len(rows),'initial_total':str(initial*len(ids)),'final_total':str(total),'violations':violations,'passed':not violations and bool(transfers)}
    print(json.dumps(result, indent=2))
    await engine.dispose()
    if not result['passed']: raise SystemExit(1)

if __name__ == '__main__':
    asyncio.run(main())
