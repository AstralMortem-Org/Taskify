from collections.abc import Sequence
from typing import Protocol


class _Positioned(Protocol):
    position: int


def next_position(items: Sequence[_Positioned]) -> int:
    return max((item.position for item in items), default=-1) + 1


def place[T: _Positioned](siblings: Sequence[T], item: T, index: int) -> list[T]:
    """Puts ``item`` at ``index`` among its siblings and renumbers them all.

    ``siblings`` may already contain the item; an out-of-range index is clamped.
    """
    ordered = [sibling for sibling in siblings if sibling != item]
    ordered.insert(max(0, index), item)
    for position, sibling in enumerate(ordered):
        sibling.position = position
    return ordered
