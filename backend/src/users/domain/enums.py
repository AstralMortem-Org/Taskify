from enum import StrEnum


class UserRole(StrEnum):
    ADMIN = "admin"
    USER = "user"


class OAuthProvider(StrEnum):
    GITHUB = "github"
    GOOGLE = "google"


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"
    PASSWORD_RESET = "password_reset"
    EMAIL_VERIFICATION = "email_verification"
    OAUTH_STATE = "oauth_state"


class ApiTokenAccess(StrEnum):
    READ = "read"
    FULL = "full"
