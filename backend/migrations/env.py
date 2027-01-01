import asyncio
from logging.config import fileConfig

from alembic import context
from sqlalchemy import pool
from sqlalchemy.engine import Connection
from sqlalchemy.ext.asyncio import async_engine_from_config

# Import every model module so Alembic registers all tables in Base.metadata.
from app.beneficiary_models import Beneficiary  # noqa: F401
from app.admin_models import AdminAuditEvent, AdminUser  # noqa: F401
from app.compliance_models import KYCRecord  # noqa: F401
from app.crm_models import SupportCase, SupportCaseEvent, SupportCaseNote  # noqa: F401
from app.config import settings
from app.models import Base
from app.merchant_models import (  # noqa: F401
    Merchant,
    MerchantApiKey,
    MerchantCheckout,
    MerchantRefund,
)
from app.payment_models import Payment  # noqa: F401
from app.internal_transfer_models import InternalWalletTransfer  # noqa: F401

config = context.config

if config.config_file_name:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata


def database_url() -> str:
    # Runtime traffic uses the pooled URL; Alembic must use the direct URL.
    database = settings.DATABASE_URL_UNPOOLED or settings.DATABASE_URL
    if not database:
        raise RuntimeError("DATABASE_URL is not configured")
    url = database.get_secret_value() if hasattr(database, "get_secret_value") else str(database)
    url = url.strip()
    if url.startswith("postgres://"):
        url = url.replace("postgres://", "postgresql+asyncpg://", 1)
    elif url.startswith("postgresql://"):
        url = url.replace("postgresql://", "postgresql+asyncpg://", 1)
    if not url.startswith("postgresql+asyncpg://"):
        raise RuntimeError("DATABASE_URL must use PostgreSQL with asyncpg")
    return url


def run_migrations_offline():
    context.configure(
        url=database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        compare_type=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def do_run_migrations(connection: Connection):
    context.configure(connection=connection, target_metadata=target_metadata, compare_type=True)
    with context.begin_transaction():
        context.run_migrations()


async def run_migrations_online():
    configuration = config.get_section(config.config_ini_section)
    configuration["sqlalchemy.url"] = database_url()
    connectable = async_engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    try:
        async with connectable.connect() as connection:
            await connection.run_sync(do_run_migrations)
    finally:
        await connectable.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    asyncio.run(run_migrations_online())
