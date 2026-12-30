from collections.abc import Iterable

from boards.domain.entities import CardLink
from boards.domain.enums import LinkKind
from boards.domain.ids import CardID


def is_known(links: Iterable[CardLink], new: CardLink) -> bool:
    """A relation reads the same from both ends."""
    ends = {new.source_id, new.target_id}
    return any(
        link.kind is new.kind
        and (link.source_id, link.target_id) == (new.source_id, new.target_id)
        or link.kind is new.kind is LinkKind.RELATES
        and {link.source_id, link.target_id} == ends
        for link in links
    )


def makes_cycle(links: Iterable[CardLink], new: CardLink) -> bool:
    if new.source_id == new.target_id:
        return True
    if new.kind is LinkKind.RELATES:
        return False
    targets: dict[CardID, list[CardID]] = {}
    for link in links:
        if link.kind is new.kind:
            targets.setdefault(link.source_id, []).append(link.target_id)
    seen: set[CardID] = set()
    waiting = [new.target_id]
    while waiting:
        card_id = waiting.pop()
        if card_id == new.source_id:
            return True
        if card_id not in seen:
            seen.add(card_id)
            waiting.extend(targets.get(card_id, ()))
    return False
