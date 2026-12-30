import pytest

from boards.domain.keys import key_from_title


@pytest.mark.parametrize(
    ("title", "key"),
    [
        ("Launch plan", "LP"),
        ("Roadmap", "ROAD"),
        ("Дорожня карта", "ДК"),
        ("2027 goals", "GOAL"),
        ("ß", "SS"),
        ("X", "TASK"),
        ("123 !", "TASK"),
        ("a b c d e f g h i j k l", "ABCDEFGHIJ"),
    ],
)
def test_key_comes_from_the_title(title, key):
    assert key_from_title(title) == key
