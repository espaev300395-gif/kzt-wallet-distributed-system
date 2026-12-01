import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from fastapi import HTTPException
from app.api.auth import router as auth_router
from app.api.wallets import router as wallet_router
from app.api.transfers import router as transfer_router
from app.api.ledger import router as ledger_router
from app.api.admin import router as admin_router
from app.db import engine
from app.redis_client import close_redis, redis_increment
from app.config import settings

logging.basicConfig(level=logging.INFO)

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()
    await close_redis()

app = FastAPI(title="KZT Wallet & Ledger API", version="1.0.0", lifespan=lifespan)
app.include_router(auth_router, prefix="/api/v1")
app.include_router(wallet_router, prefix="/api/v1")
app.include_router(transfer_router, prefix="/api/v1")
app.include_router(ledger_router, prefix="/api/v1")
app.include_router(admin_router, prefix="/api/v1")

@app.exception_handler(SQLAlchemyError)
async def database_error(request: Request, exc: SQLAlchemyError):
    logging.exception("Database operation failed")
    return JSONResponse(status_code=503, content={"detail": "Database operation unavailable"})

@app.exception_handler(OSError)
async def connection_error(request: Request, exc: OSError):
    logging.exception("Connection failed")
    return JSONResponse(status_code=503, content={"detail": "Service unavailable"})

@app.middleware("http")
async def rate_limit(request: Request, call_next):
    if request.url.path.startswith("/api/"):
        client = request.client.host if request.client else "unknown"
        count = await redis_increment(f"rate:{client}")
        if count is not None and count > settings.rate_limit_per_minute:
            return JSONResponse(status_code=429, content={"detail": "Rate limit exceeded"})
    return await call_next(request)

@app.get("/health/live", tags=["health"])
async def live(): return {"status": "ok"}

@app.get("/health/ready", tags=["health"])
async def ready():
    try:
        async with engine.connect() as conn:
            await conn.execute(text("SELECT 1"))
    except (SQLAlchemyError, OSError):
        raise HTTPException(503, "Database unavailable")
    return {"status": "ready"}

@app.get("/metrics", tags=["health"])
async def metrics(): return {"service": "kzt-wallet", "status": "ok"}
