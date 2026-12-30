import pytest

from shared.domain.exceptions import ValidationError
from shared.domain.storage import MediaKey


class TestMediaKeyValidation:
    def test_double_slash_raises_validation_error(self):
        with pytest.raises(ValidationError):
            MediaKey("users//1/avatar.png")

    def test_plain_key_is_accepted(self):
        assert MediaKey("users/1/avatar.png").value == "users/1/avatar.png"


class TestMediaKeyProperties:
    def test_filename_is_last_segment(self):
        assert MediaKey("users/1/avatar.png").filename == "avatar.png"

    def test_extension_includes_the_dot(self):
        assert MediaKey("users/1/avatar.png").extension == ".png"

    def test_parent_is_the_containing_path(self):
        assert MediaKey("users/1/avatar.png").parent == "users/1"

    def test_parent_is_empty_string_at_the_root(self):
        assert MediaKey("avatar.png").parent == ""


class TestMediaKeyJoin:
    def test_join_appends_segments(self):
        key = MediaKey("users").join("1", "avatar.png")

        assert key == MediaKey("users/1/avatar.png")

    def test_join_returns_a_new_key(self):
        original = MediaKey("users")

        joined = original.join("1")

        assert original.value == "users"
        assert joined.value == "users/1"
