from enum import StrEnum, auto
from functools import lru_cache
from pathlib import Path
from typing import Self

from pydantic import (
    AliasChoices,
    Field,
    PostgresDsn,
    RedisDsn,
    SecretStr,
    model_validator,
)
from pydantic_settings import BaseSettings, SettingsConfigDict

ROOT_PATH = Path(__file__).parents[3]


class Environment(StrEnum):
    PROD = auto()
    DEV = auto()
    TEST = auto()


class AppConfig(BaseSettings):
    # Default executor for asyncio.to_thread (password hashing, blocking SDK calls), per process.
    threadpool_size: int = Field(default=8, alias="THREADPOOL_SIZE")
    # Where links in emails lead, without a trailing slash.
    frontend_url: str = Field(default="http://localhost:3000", alias="FRONTEND_URL")


class DBConfig(BaseSettings):
    url: PostgresDsn | None = Field(alias="URL", default=None)
    # Per process. Budget: (api workers + celery children) * (pool + overflow)
    # must stay below Postgres max_connections.
    pool_size: int = Field(default=5, alias="POOL_SIZE")
    max_overflow: int = Field(default=5, alias="MAX_OVERFLOW")
    pool_timeout: int = Field(default=10, alias="POOL_TIMEOUT")
    pool_recycle: int = Field(default=1800, alias="POOL_RECYCLE")
    pre_ping: bool = Field(default=True, alias="PRE_PING")
    timeout: int = Field(default=5, alias="TIMEOUT")
    command_timeout: int = Field(default=30, alias="COMMAND_TIMEOUT")
    # Celery children run one task at a time, so they need a tiny pool.
    worker_pool_size: int = Field(default=2, alias="WORKER_POOL_SIZE")


class CacheConfig(BaseSettings):
    redis_url: RedisDsn | None = Field(alias="REDIS_URL", default=None)
    # In front of every key and channel, also Celery's. For a Redis shared with others.
    redis_key_prefix: str = Field(default="", alias="REDIS_KEY_PREFIX")
    max_connections: int = Field(default=50, alias="MAX_CONNECTIONS")
    socket_timeout: float = Field(default=5, alias="SOCKET_TIMEOUT")
    connect_timeout: float = Field(default=5, alias="CONNECT_TIMEOUT")


class HTTPClientConfig(BaseSettings):
    timeout: float = Field(default=10, alias="TIMEOUT")
    max_connections: int = Field(default=100, alias="MAX_CONNECTIONS")
    max_keepalive: int = Field(default=20, alias="MAX_KEEPALIVE")


class CeleryConfig(BaseSettings):
    # Empty: CACHE__REDIS_URL.
    broker_url: RedisDsn | None = Field(alias="BROKER_URL", default=None)
    backend_url: RedisDsn | None = Field(alias="BACKEND_URL", default=None)


class JWTConfig(BaseSettings):
    secret_key: SecretStr = Field(default=SecretStr(""), alias="SECRET_KEY")
    algorithm: str = Field(default="HS256", alias="ALGORITHM")
    access_token_lifetime: int = Field(default=900, alias="ACCESS_TOKEN_LIFETIME")
    refresh_token_lifetime: int = Field(
        default=1_209_600, alias="REFRESH_TOKEN_LIFETIME"
    )
    password_reset_token_lifetime: int = Field(
        default=3600, alias="PASSWORD_RESET_TOKEN_LIFETIME"
    )
    email_verification_token_lifetime: int = Field(
        default=86400, alias="EMAIL_VERIFICATION_TOKEN_LIFETIME"
    )
    oauth_state_lifetime: int = Field(default=600, alias="OAUTH_STATE_LIFETIME")


class OAuthConfig(BaseSettings):
    github_client_id: str = Field(default="", alias="GITHUB_CLIENT_ID")
    github_client_secret: SecretStr = Field(
        default=SecretStr(""), alias="GITHUB_CLIENT_SECRET"
    )
    # Frontend page GitHub redirects back to, e.g. https://<app>/auth/github
    github_redirect_url: str = Field(default="", alias="GITHUB_REDIRECT_URL")
    google_client_id: str = Field(default="", alias="GOOGLE_CLIENT_ID")
    google_client_secret: SecretStr = Field(
        default=SecretStr(""), alias="GOOGLE_CLIENT_SECRET"
    )
    # The same for Google: https://<app>/auth/google
    google_redirect_url: str = Field(default="", alias="GOOGLE_REDIRECT_URL")


class SMTPSecurity(StrEnum):
    STARTTLS = "starttls"
    TLS = "tls"
    NONE = "none"


class EmailConfig(BaseSettings):
    # Empty: emails are only logged.
    smtp_host: str = Field(default="", alias="SMTP_HOST")
    smtp_port: int = Field(default=587, alias="SMTP_PORT")
    smtp_security: SMTPSecurity = Field(
        default=SMTPSecurity.STARTTLS, alias="SMTP_SECURITY"
    )
    smtp_username: str = Field(default="", alias="SMTP_USERNAME")
    smtp_password: SecretStr = Field(default=SecretStr(""), alias="SMTP_PASSWORD")
    sender: str = Field(default="Taskify <no-reply@localhost>", alias="SENDER")


class StorageConfig(BaseSettings):
    bucket: str = Field(default="", alias="BUCKET")
    region: str | None = Field(default=None, alias="REGION")
    # Override for S3-compatible backends (e.g. MinIO). Unset uses real AWS.
    endpoint_url: str | None = Field(default=None, alias="ENDPOINT_URL")
    access_key: SecretStr | None = Field(default=None, alias="ACCESS_KEY")
    secret_key: SecretStr | None = Field(default=None, alias="SECRET_KEY")
    max_pool_connections: int = Field(default=20, alias="MAX_POOL_CONNECTIONS")
    upload_expiry: int = Field(default=3600, alias="UPLOAD_EXPIRY")
    download_expiry: int = Field(default=3600, alias="DOWNLOAD_EXPIRY")


class CORSConfig(BaseSettings):
    # Origins as a JSON list, e.g. CORS__ALLOW_ORIGINS=["http://localhost:3000"].
    allow_origins: list[str] = Field(default_factory=list, alias="ALLOW_ORIGINS")
    allow_credentials: bool = Field(default=True, alias="ALLOW_CREDENTIALS")
    allow_methods: list[str] = Field(
        default_factory=lambda: ["*"], alias="ALLOW_METHODS"
    )
    allow_headers: list[str] = Field(
        default_factory=lambda: ["*"], alias="ALLOW_HEADERS"
    )


class LogLevel(StrEnum):
    CRITICAL = "CRITICAL"
    ERROR = "ERROR"
    WARNING = "WARNING"
    INFO = "INFO"
    DEBUG = "DEBUG"


class ObservabilityConfig(BaseSettings):
    # The OTEL_* and SENTRY_* names are the standard ones, which AutoDeploy sets.
    service_name: str = Field(
        default="backend",
        alias="SERVICE_NAME",
        validation_alias=AliasChoices("SERVICE_NAME", "OTEL_SERVICE_NAME"),
    )
    log_level: LogLevel = Field(default=LogLevel.INFO, alias="LOG_LEVEL")
    # JSON lines by default (Alloy parses them); true switches to a readable console for local runs.
    log_console: bool = Field(default=False, alias="LOG_CONSOLE")

    # Grafana Tempo / OpenTelemetry. Traces are exported over OTLP gRPC when
    # an endpoint is set, e.g. "http://tempo:4317".
    otlp_endpoint: str | None = Field(
        default=None,
        alias="OTLP_ENDPOINT",
        validation_alias=AliasChoices("OTLP_ENDPOINT", "OTEL_EXPORTER_OTLP_ENDPOINT"),
    )
    otlp_insecure: bool = Field(default=True, alias="OTLP_INSECURE")
    # Share of root traces kept (children follow the parent). 1.0 costs ~8% CPU
    # under load; use ~0.1 in prod.
    trace_sample_ratio: float = Field(default=1.0, alias="TRACE_SAMPLE_RATIO")

    # Prometheus. Metrics are exposed on the app's /metrics endpoint, and on a
    # standalone HTTP server (this port) for Celery workers.
    metrics_enabled: bool = Field(default=True, alias="METRICS_ENABLED")
    metrics_port: int = Field(default=9100, alias="METRICS_PORT")

    # Sentry. Disabled when the DSN is empty.
    sentry_dsn: str | None = Field(default=None, alias="SENTRY_DSN")
    # Empty: ENV.
    sentry_environment: str | None = Field(default=None, alias="SENTRY_ENVIRONMENT")
    sentry_traces_sample_rate: float = Field(
        default=0.0, alias="SENTRY_TRACES_SAMPLE_RATE"
    )
    # Deploy sets it to the git sha so errors are grouped per release.
    sentry_release: str | None = Field(default=None, alias="SENTRY_RELEASE")

    # Pyroscope continuous profiling, e.g. "http://alloy:4040". Disabled when empty.
    pyroscope_server_address: str | None = Field(
        default=None, alias="PYROSCOPE_SERVER_ADDRESS"
    )


class Config(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ROOT_PATH / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
        env_nested_delimiter="__",
        hide_input_in_errors=True,  # never echo secrets in a validation error
    )

    environment: Environment = Field(default=Environment.DEV, alias="ENV")
    app: AppConfig = Field(alias="APP", default_factory=AppConfig)
    database: DBConfig = Field(alias="DATABASE", default_factory=DBConfig)
    cache: CacheConfig = Field(alias="CACHE", default_factory=CacheConfig)
    http: HTTPClientConfig = Field(alias="HTTP", default_factory=HTTPClientConfig)
    oauth: OAuthConfig = Field(alias="OAUTH", default_factory=OAuthConfig)
    email: EmailConfig = Field(alias="EMAIL", default_factory=EmailConfig)
    celery: CeleryConfig = Field(alias="CELERY", default_factory=CeleryConfig)
    storage: StorageConfig = Field(alias="STORAGE", default_factory=StorageConfig)
    jwt: JWTConfig = Field(alias="JWT", default_factory=JWTConfig)
    cors: CORSConfig = Field(alias="CORS", default_factory=CORSConfig)
    observability: ObservabilityConfig = Field(
        alias="OBSERVABILITY", default_factory=ObservabilityConfig
    )

    @model_validator(mode="after")
    def _celery_uses_the_cache_redis(self) -> Self:
        self.celery.broker_url = self.celery.broker_url or self.cache.redis_url
        self.celery.backend_url = self.celery.backend_url or self.cache.redis_url
        return self

    @model_validator(mode="after")
    def _require_strong_secrets_in_prod(self) -> Self:
        secret = self.jwt.secret_key.get_secret_value()
        if self.environment is Environment.PROD and len(secret.encode()) < 32:
            raise ValueError("JWT__SECRET_KEY must be a random value of 32+ bytes")
        return self


@lru_cache
def get_config() -> Config:
    return Config()
