from datetime import datetime
from typing import ClassVar

from sqlalchemy import BIGINT, TIMESTAMP, MetaData, String, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column

_NAMING_CONVENTION = {
    "ix": "ix_%(column_0_label)s",
    "uq": "uq_%(table_name)s_%(column_0_name)s",
    "ck": "ck_%(table_name)s_%(constraint_name)s",
    "fk": "fk_%(table_name)s_%(column_0_name)s_%(referred_table_name)s",
    "pk": "pk_%(table_name)s",
}


class BaseORM(DeclarativeBase):
    metadata = MetaData(naming_convention=_NAMING_CONVENTION)
    type_annotation_map: ClassVar[dict] = {
        int: BIGINT,
        datetime: TIMESTAMP(timezone=True),
        str: String(length=255),
        dict: JSONB(),
    }

    created_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        TIMESTAMP(True), server_default=func.now(), onupdate=func.now()
    )
