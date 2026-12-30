from sqlalchemy.ext.asyncio import (
    AsyncEngine,
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)

from shared.infrastructure.config import DBConfig


def new_engine(
    config: DBConfig,
    *,
    application_name: str,
    pool_size: int | None = None,
    max_overflow: int | None = None,
) -> AsyncEngine:
    return create_async_engine(
        str(config.url),
        pool_size=config.pool_size if pool_size is None else pool_size,
        max_overflow=config.max_overflow if max_overflow is None else max_overflow,
        pool_timeout=config.pool_timeout,
        pool_recycle=config.pool_recycle,
        pool_pre_ping=config.pre_ping,
        connect_args={
            "timeout": config.timeout,
            "command_timeout": config.command_timeout,
            # JIT only pays off for long analytical queries; OLTP pays its compile cost.
            "server_settings": {"application_name": application_name, "jit": "off"},
        },
    )


def new_session_maker(engine: AsyncEngine) -> async_sessionmaker[AsyncSession]:
    return async_sessionmaker(
        engine,
        class_=AsyncSession,
        autoflush=False,
        expire_on_commit=False,
    )
