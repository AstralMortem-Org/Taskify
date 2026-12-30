"""Single source of truth for test data.

Import as a namespace and build everything through the ``make_*`` helpers::

    from tests import factories as f

    user = f.make_user(is_active=False)
    cmd = f.make_login_command(login=f.EMAIL)

If a field's shape changes, update the builder here once instead of editing
every test. Canonical constants (ids, email, password) live alongside the
builders so assertions can reference them by name.
"""

from tests.factories.boards import (
    BOARD_ID,
    STRANGER_ID,
    make_board,
    make_card,
    make_label,
    make_list,
)
from tests.factories.commands import (
    make_change_password_command,
    make_confirm_password_reset_command,
    make_current_user_query,
    make_login_command,
    make_logout_command,
    make_refresh_command,
    make_register_command,
    make_request_password_reset_command,
    make_update_profile_command,
)
from tests.factories.tokens import make_token_payload
from tests.factories.users import (
    EMAIL,
    FULL_NAME,
    OTHER_USER_ID,
    PASSWORD,
    USER_ID,
    USERNAME,
    make_oauth_identity,
    make_user,
)
from tests.factories.workspaces import ADMIN_ID, WORKSPACE_ID, make_workspace

__all__ = [
    "ADMIN_ID",
    "BOARD_ID",
    "EMAIL",
    "FULL_NAME",
    "OTHER_USER_ID",
    "PASSWORD",
    "STRANGER_ID",
    "USERNAME",
    "USER_ID",
    "WORKSPACE_ID",
    "make_board",
    "make_card",
    "make_change_password_command",
    "make_confirm_password_reset_command",
    "make_current_user_query",
    "make_label",
    "make_list",
    "make_login_command",
    "make_logout_command",
    "make_oauth_identity",
    "make_refresh_command",
    "make_register_command",
    "make_request_password_reset_command",
    "make_token_payload",
    "make_update_profile_command",
    "make_user",
    "make_workspace",
]
