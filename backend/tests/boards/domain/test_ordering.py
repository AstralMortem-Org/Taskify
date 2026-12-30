import pytest

from boards.domain.ordering import next_position, place
from tests import factories as f


def _lists():
    return [f.make_list(title=t, position=i) for i, t in enumerate("abc")]


@pytest.mark.parametrize(
    ("moved", "index", "expected"),
    [
        pytest.param(0, 2, "bca", id="down"),
        pytest.param(2, 0, "cab", id="up"),
        pytest.param(1, 1, "abc", id="same-place"),
        pytest.param(0, 99, "bca", id="past-the-end"),
    ],
)
def test_place_moves_within_siblings(moved, index, expected):
    lists = _lists()

    ordered = place(lists, lists[moved], index)

    assert "".join(item.title for item in ordered) == expected
    assert [item.position for item in ordered] == [0, 1, 2]


def test_place_inserts_a_newcomer():
    ordered = place(_lists(), f.make_list(title="x"), 1)

    assert "".join(item.title for item in ordered) == "axbc"


def test_next_position_survives_gaps():
    assert next_position([]) == 0
    assert next_position([f.make_list(position=0), f.make_list(position=5)]) == 6
