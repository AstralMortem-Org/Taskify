from tests import factories as f
from tests.fakes.hasher import fake_digest
from users.domain.entities import User
from users.domain.enums import UserRole
from users.domain.ids import OAuthAccountID, UserID
from users.domain.value_objects import Email


def _create(**fields) -> User:
    return User.create(email=Email(f.EMAIL), password=fake_digest("pw"), **fields)


class TestUserCreate:
    def test_defaults_are_user_role_and_active(self):
        user = _create()

        assert isinstance(user.id, UserID)
        assert user.role is UserRole.USER
        assert user.is_active is True

    def test_create_mints_a_fresh_id_each_time(self):
        assert _create().id != _create().id

    def test_missing_username_is_derived_from_the_email(self):
        assert len(_create().username) == 20
        assert _create(username="ada").username == "ada"


class TestUpdateProfile:
    def test_omitted_fields_are_left_unchanged(self):
        user = f.make_user()

        user.update_profile(username="grace")

        assert (user.username, user.full_name) == ("grace", f.FULL_NAME)
        assert user.email == Email(f.EMAIL)

    def test_empty_full_name_clears_it(self):
        user = f.make_user()

        user.update_profile(full_name="")

        assert user.full_name is None


class TestOAuth:
    def test_linking_the_same_account_twice_refreshes_it(self):
        user = f.make_user()

        user.link_oauth(f.make_oauth_identity(access_token="old"))
        user.link_oauth(f.make_oauth_identity(access_token="new"))

        (account,) = user.oauth_accounts
        assert account.identity.access_token == "new"

    def test_unlink_reports_whether_the_account_was_there(self):
        user = f.make_user()
        user.link_oauth(f.make_oauth_identity())

        assert user.unlink_oauth(OAuthAccountID()) is False
        assert user.unlink_oauth(user.oauth_accounts[0].id) is True
        assert user.oauth_accounts == []


class TestUserEquality:
    # Entities have identity: equality and hashing go by id only (IDEntity).
    def test_same_id_but_differing_fields_are_equal(self):
        a = f.make_user(id=f.USER_ID, full_name="Ada")
        b = f.make_user(id=f.USER_ID, full_name="Grace")

        assert a == b

    def test_users_with_different_ids_are_not_equal(self):
        a = f.make_user(id=f.USER_ID)
        b = f.make_user(id=f.OTHER_USER_ID)

        assert a != b

    def test_user_is_not_equal_to_a_non_entity(self):
        assert f.make_user() != object()

    def test_hash_follows_the_id(self):
        a = f.make_user(id=f.USER_ID, full_name="Ada")
        b = f.make_user(id=f.USER_ID, full_name="Grace")

        assert hash(a) == hash(b)
        assert len({a, b}) == 1
