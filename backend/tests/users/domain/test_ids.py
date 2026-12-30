import uuid

from users.domain.ids import UserID


class TestUserID:
    def test_defaults_to_a_random_uuid(self):
        assert isinstance(UserID().value, uuid.UUID)

    def test_two_default_ids_are_distinct(self):
        assert UserID() != UserID()

    def test_wraps_a_given_uuid(self):
        raw = uuid.UUID("00000000-0000-0000-0000-000000000001")

        assert UserID(raw).value == raw

    def test_same_uuid_compares_equal_and_hashes_equal(self):
        raw = uuid.uuid4()

        assert UserID(raw) == UserID(raw)
        assert hash(UserID(raw)) == hash(UserID(raw))

    def test_str_renders_the_uuid(self):
        raw = uuid.UUID("00000000-0000-0000-0000-000000000001")

        assert str(UserID(raw)) == str(raw)
