"""Create the first administrator account from a trusted deployment shell.

Required environment variables: DATABASE_URL, ADMIN_EMAIL, ADMIN_PASSWORD.
Never commit the password or run this against an unverified production database.
Run from the backend directory after the reviewed migrations have been applied.
"""

import asyncio
import os
import uuid

from sqlalchemy import select
from sqlalchemy.engine import make_url
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.admin_models import AdminUser
from app.security import hash_password


async def main() -> None:
    database_url = os.environ["DATABASE_URL"].strip()
    email = os.environ["ADMIN_EMAIL"].strip().lower()
    password = os.environ["ADMIN_PASSWORD"]
    role = os.environ.get("ADMIN_ROLE", "super_admin")
    if role not in {"super_admin", "compliance_admin", "finance_admin", "support_admin"}:
        raise ValueError("Unsupported administrator role.")
    parsed_url = make_url(database_url)
    if parsed_url.get_backend_name() != "postgresql":
        raise ValueError("DATABASE_URL must use PostgreSQL.")
    engine = create_async_engine(
        parsed_url.set(drivername="postgresql+asyncpg"),
        pool_pre_ping=True,
    )
    sessions = async_sessionmaker(engine, expire_on_commit=False)
    try:
        async with sessions() as db:
            existing = await db.execute(
                select(AdminUser).where(AdminUser.email == email)
            )
            if existing.scalar_one_or_none():
                raise RuntimeError("An administrator with this email already exists.")
            db.add(
                AdminUser(
                    id=uuid.uuid4(),
                    email=email,
                    password_hash=hash_password(password),
                    role=role,
                    is_active=True,
                )
            )
            await db.commit()
    finally:
        await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
