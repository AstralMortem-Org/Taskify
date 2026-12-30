from shared.infrastructure.config import DBConfig
from shared.infrastructure.db.conn import new_engine

URL = "postgresql+asyncpg://u:p@localhost:5432/db"


def test_engine_uses_configured_pool():
    engine = new_engine(
        DBConfig(URL=URL, POOL_SIZE=3, MAX_OVERFLOW=1), application_name="t"
    )

    assert engine.pool.size() == 3
    assert engine.pool._max_overflow == 1  # type: ignore[attr-defined]


def test_worker_override_shrinks_the_pool():
    engine = new_engine(
        DBConfig(URL=URL), application_name="t", pool_size=2, max_overflow=0
    )

    assert engine.pool.size() == 2
    assert engine.pool._max_overflow == 0  # type: ignore[attr-defined]
