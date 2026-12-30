import uuid
from dataclasses import dataclass, field
from typing import Generic, TypeVar

from shared.domain.exceptions import ValidationError

_T = TypeVar("_T")


@dataclass(slots=True, frozen=True)
class ValueObject:
    def __post_init__(self):
        try:
            self.validate()
        except (TypeError, ValueError) as exc:
            raise ValidationError(
                {
                    **getattr(exc, "extra", {}),
                }
            )

    def validate(self):
        pass


@dataclass(slots=True, frozen=True)
class DefaultVO(ValueObject, Generic[_T]):
    value: _T

    def __str__(self) -> str:
        return str(self.value)


@dataclass(slots=True, frozen=True)
class IntVO(DefaultVO[int]):
    def __int__(self) -> int:
        return int(self.value)


@dataclass(slots=True, frozen=True)
class UuidVO(DefaultVO[uuid.UUID]):
    value: uuid.UUID = field(default_factory=uuid.uuid4)
