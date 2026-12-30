from boards.domain.card_keys import find_card_numbers


def test_finds_the_cards_of_this_board_once():
    texts = ["ROAD-42 and road-7: fix", "feature/ROAD-42-login", "fix_ROAD-9", None]
    assert find_card_numbers("ROAD", texts) == [42, 7, 9]


def test_does_not_take_other_words_for_keys():
    texts = ["BROAD-1 ROAD-2nd ROAD- ROADS-3 ROAD-99999999999"]
    assert find_card_numbers("ROAD", texts) == []
