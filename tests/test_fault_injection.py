from unittest.mock import AsyncMock
import pytest
from httpx import ASGITransport, AsyncClient
from app.main import app
from app.redis_client import redis_client, redis_increment, close_redis

pytestmark=pytest.mark.fault_injection

async def test_redis_degradation_is_non_fatal(monkeypatch):
    monkeypatch.setattr(redis_client,'incr',AsyncMock(side_effect=ConnectionError('injected Redis outage')))
    assert await redis_increment('rate:test') is None
    async with AsyncClient(transport=ASGITransport(app=app),base_url='http://test') as client:
        r=await client.get('/api/v1/auth/me')
        assert r.status_code==401  # reaches authentication, rather than crashing in middleware
        assert (await client.get('/health/live')).json()=={'status':'ok'}

@pytest.mark.parametrize('count',[1,2])
async def test_redis_counter_and_expiry(monkeypatch,count):
    monkeypatch.setattr(redis_client,'incr',AsyncMock(return_value=count))
    expiry=AsyncMock(); monkeypatch.setattr(redis_client,'expire',expiry)
    assert await redis_increment('key',30)==count
    if count==1: expiry.assert_awaited_once_with('key',30)
    else: expiry.assert_not_awaited()

async def test_redis_close_error(monkeypatch):
    close=AsyncMock(side_effect=ConnectionError('injected')); monkeypatch.setattr(redis_client,'aclose',close)
    await close_redis(); close.assert_awaited_once()

async def test_rate_limit(monkeypatch):
    monkeypatch.setattr('app.main.redis_increment',AsyncMock(return_value=10**6))
    async with AsyncClient(transport=ASGITransport(app=app),base_url='http://test') as client:
        assert (await client.get('/api/v1/auth/me')).status_code==429
        assert (await client.get('/metrics')).status_code==200


async def test_database_readiness_failure(monkeypatch):
    from unittest.mock import MagicMock

    connection = MagicMock()
    connection.__aenter__ = AsyncMock(
        side_effect=OSError("injected database outage")
    )

    fake_engine = MagicMock()
    fake_engine.connect.return_value = connection

    monkeypatch.setattr("app.main.engine", fake_engine)

    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test"
    ) as client:
        assert (await client.get("/health/live")).status_code == 200
        assert (await client.get("/health/ready")).status_code == 503
