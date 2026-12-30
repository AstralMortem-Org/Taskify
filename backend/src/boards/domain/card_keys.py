import re
from collections.abc import Iterable

_MOST = 20  # cards one text may name; more is not about any of them


def find_card_numbers(board_key: str, texts: Iterable[str | None]) -> list[int]:
    """Numbers of the cards named like ROAD-42 anywhere in the texts."""
    pattern = re.compile(
        rf"(?<![^\W_]){re.escape(board_key)}-(\d{{1,9}})(?!\w)", re.IGNORECASE
    )
    found = {
        int(number): None for text in texts if text for number in pattern.findall(text)
    }
    return list(found)[:_MOST]
