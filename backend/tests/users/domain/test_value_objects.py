import pytest

from shared.domain.exceptions import ValidationError
from users.domain.value_objects import Email, HashedPassword


class TestEmail:
    def test_normalizes_case_and_surrounding_whitespace(self):
        email = Email("  User@Example.COM  ")

        assert email.value == "user@example.com"

    def test_equal_after_normalization(self):
        assert Email("USER@example.com") == Email("user@example.com")

    @pytest.mark.parametrize(
        "raw",
        [
            pytest.param("not-an-email", id="no-at"),
            pytest.param("a@b", id="no-dot"),
            pytest.param("a b@c.com", id="internal-space"),
            pytest.param("@example.com", id="no-local-part"),
            pytest.param("", id="empty"),
        ],
    )
    def test_invalid_email_raises_validation_error(self, raw):
        with pytest.raises(ValidationError):
            Email(raw)


class TestHashedPassword:
    def test_wraps_non_empty_digest(self):
        assert HashedPassword("abc").value == "abc"

    def test_empty_digest_raises_validation_error(self):
        with pytest.raises(ValidationError):
            HashedPassword("")
