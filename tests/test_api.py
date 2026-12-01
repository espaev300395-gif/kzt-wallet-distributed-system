import pytest
from decimal import Decimal
from uuid import uuid4
from sqlalchemy import select, func
from app.db import SessionLocal
from app.models import Transfer, LedgerEntry, Wallet

pytestmark = pytest.mark.integration
P = '/api/v1'

def body(accounts, amount='25.00', **kwargs):
    a,b=accounts['wallets']
    return dict(sender_wallet_id=str(a.id), receiver_wallet_id=str(b.id), amount=amount, currency='KZT', **kwargs)

async def post(client, accounts, key='transfer-1', amount='25.00', **kwargs):
    return await client.post(P+'/transfers', json=body(accounts, amount, **kwargs), headers={**accounts['headers'][0], 'Idempotency-Key':key})

async def test_register_login_profile(client):
    data={'email':'new@example.com','password':'Password123!'}
    r=await client.post(P+'/auth/register',json=data)
    assert r.status_code==201, r.text
    assert (await client.post(P+'/auth/register',json=data)).status_code==409
    r=await client.post(P+'/auth/login',json=data)
    assert r.status_code==200, r.text
    h={'Authorization':'Bearer '+r.json()['access_token']}
    me=await client.get(P+'/auth/me',headers=h)
    assert me.status_code==200 and me.json()['email']==data['email']
    assert (await client.post(P+'/auth/login',json={**data,'password':'WrongPass123'})).status_code==401
    assert (await client.post(P+'/auth/login',json={**data,'email':'missing@example.com'})).status_code==401

async def test_wallet_create_list_detail_balance_history(client, accounts):
    h=accounts['headers'][0]
    r=await client.post(P+'/wallets',json={'currency':'kzt'},headers=h)
    assert r.status_code==201, r.text
    w=r.json(); wid=w['id']; assert w['currency']=='KZT' and Decimal(w['balance'])==0
    r=await client.get(P+'/wallets/me',headers=h)
    assert r.status_code==200 and wid in [x['id'] for x in r.json()]
    for suffix in ['', '/balance', '/transactions?direction=debit']:
        r=await client.get(P+'/wallets/'+wid+suffix,headers=h)
        assert r.status_code==200, r.text
        assert (await client.get(P+'/wallets/'+wid+suffix,headers=accounts['headers'][1])).status_code==404
    assert (await client.get(P+'/wallets/not-a-uuid',headers=h)).status_code==422

async def test_transfer_and_ledger(client, accounts):
    r=await post(client,accounts)
    assert r.status_code==201, r.text
    tid=r.json()['id']; a,b=accounts['wallets']; h=accounts['headers'][0]
    async with SessionLocal() as db:
        assert (await db.get(Wallet,a.id)).balance==Decimal('75')
        assert (await db.get(Wallet,b.id)).balance==Decimal('25')
        entries=list(await db.scalars(select(LedgerEntry)))
        assert sorted((e.direction,e.amount) for e in entries)==[('credit',Decimal('25')),('debit',Decimal('25'))]
        assert all(str(e.transfer_id)==tid for e in entries)
    assert (await client.get(P+'/transfers/'+tid,headers=h)).status_code==200
    assert (await client.get(P+'/transfers/'+tid,headers=accounts['headers'][1])).status_code==200
    assert (await client.get(P+'/transfers/'+tid,headers=accounts['headers'][2])).status_code==404
    r=await client.get(P+'/ledger/entries',headers=h)
    assert r.status_code==200 and len(r.json())==1 and r.json()[0]['direction']=='debit'
    r=await client.get(P+f'/wallets/{a.id}/transactions?direction=debit',headers=h)
    assert r.status_code==200 and r.json()['total']==1

async def test_idempotency_replay_and_conflict(client, accounts):
    first=await post(client,accounts)
    assert first.status_code==201, first.text
    again=await post(client,accounts)
    assert again.status_code==201 and again.json()['id']==first.json()['id'], again.text
    changed=await post(client,accounts,amount='10')
    assert changed.status_code==409
    async with SessionLocal() as db:
        assert await db.scalar(select(func.count()).select_from(Transfer))==1
        assert (await db.get(Wallet,accounts['wallets'][0].id)).balance==Decimal('75')

@pytest.mark.parametrize('case,expected',[('funds',409),('same',400),('currency',400),('missing',404),('foreign',404),('frozen',423),('no_key',400),('zero',422)])
async def test_transfer_rejected(client, accounts, case, expected):
    payload=body(accounts); h={**accounts['headers'][0],'Idempotency-Key':'reject'}
    if case=='funds': payload['amount']='101'
    if case=='same': payload['receiver_wallet_id']=payload['sender_wallet_id']
    if case=='currency': payload['currency']='USD'
    if case=='missing': payload['receiver_wallet_id']=str(uuid4())
    if case=='foreign': h={**accounts['headers'][1],'Idempotency-Key':'reject'}
    if case=='no_key': h.pop('Idempotency-Key')
    if case=='zero': payload['amount']='0'
    if case=='frozen':
        async with SessionLocal() as db:
            w=await db.get(Wallet,accounts['wallets'][0].id); w.is_frozen=True; await db.commit()
    r=await client.post(P+'/transfers',json=payload,headers=h)
    assert r.status_code==expected, r.text
    async with SessionLocal() as db:
        assert await db.scalar(select(func.count()).select_from(Transfer))==0
        assert (await db.get(Wallet,accounts['wallets'][0].id)).balance==Decimal('100')

async def test_admin_and_audit(client, accounts):
    h=accounts['headers'][2]; user=accounts['headers'][0]; wid=accounts['wallets'][0].id
    for url in ['/admin/users','/admin/wallets','/admin/audit-logs']:
        assert (await client.get(P+url,headers=user)).status_code==403
        assert (await client.get(P+url,headers=h)).status_code==200
    for action in ['freeze','unfreeze']:
        r=await client.patch(P+f'/wallets/{wid}/{action}',headers=h)
        assert r.status_code==200 and r.json()['is_frozen']==(action=='freeze'), r.text
        assert (await client.patch(P+f'/wallets/{uuid4()}/{action}',headers=h)).status_code==404
    r=await client.get(P+f'/admin/wallets?owner_id={accounts["users"][0].id}&frozen=false',headers=h)
    assert r.status_code==200 and r.json()['total']==1
    r=await client.get(P+'/admin/audit-logs?action=wallet.frozen',headers=h)
    assert r.status_code==200 and r.json()['total']==1

async def test_health_ready(client):
    assert (await client.get('/health/ready')).json()=={'status':'ready'}

async def test_transfer_rolls_back_when_ledger_write_fails(client, accounts, monkeypatch):
    from unittest.mock import AsyncMock
    from app.services import ledger
    from app.models import IdempotencyRecord
    monkeypatch.setattr(ledger,'write_audit',AsyncMock(side_effect=RuntimeError('injected write failure')))
    with pytest.raises(RuntimeError, match='injected write failure'):
        await post(client,accounts)
    async with SessionLocal() as db:
        a,b=[await db.get(Wallet,w.id) for w in accounts['wallets']]
        assert (a.balance,b.balance)==(Decimal('100'),Decimal('0'))
        for model in [Transfer,LedgerEntry,IdempotencyRecord]:
            assert await db.scalar(select(func.count()).select_from(model))==0
