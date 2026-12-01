import asyncio
from app.db import SessionLocal, engine
from app.models import User
from app.security import hash_password
from app.services.ledger import create_wallet


async def main():
    async with SessionLocal() as db:
        user = User(email="demo@example.com", password_hash=hash_password("Password123!"))
        db.add(user)
        await db.commit()
        await db.refresh(user)
        await create_wallet(db, user, "KZT")
        print("Seeded demo@example.com / Password123!")
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
