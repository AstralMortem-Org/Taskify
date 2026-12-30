from typing import Any

import orjson
from pydantic import BaseModel


def _default(obj: Any) -> Any:
    if isinstance(obj, BaseModel):
        return obj.model_dump()
    raise TypeError(f"Type is not serializable: {type(obj).__name__}")


class OrjsonSerializer:
    _OPTIONS = (
        orjson.OPT_NON_STR_KEYS
        | orjson.OPT_SERIALIZE_UUID
        | orjson.OPT_NAIVE_UTC
        | orjson.OPT_SERIALIZE_DATACLASS
    )

    @classmethod
    def dumps(cls, value: Any) -> bytes:
        return orjson.dumps(value, default=_default, option=cls._OPTIONS)

    @classmethod
    def loads(cls, data: bytes | str) -> Any:
        return orjson.loads(data)
