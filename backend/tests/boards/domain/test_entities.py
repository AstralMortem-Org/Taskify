from tests import factories as f


def test_republishing_revokes_the_old_link():
    board = f.make_board()
    board.publish()
    first = board.public_hash

    board.publish()
    assert board.public_hash == first

    board.unpublish()
    board.publish()
    assert board.public_hash != first


def test_owner_is_never_added_as_a_member():
    board = f.make_board()

    board.add_member(board.owner_id)
    board.add_member(f.OTHER_USER_ID)

    assert board.member_ids == {f.OTHER_USER_ID}
