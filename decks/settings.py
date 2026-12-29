from enum import StrEnum
from pathlib import Path
from typing import Literal, Self

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

from decks import limits
from decks.storages.models import StorageBackend


class AgentBackend(StrEnum):
    """What runs the agents."""

    OPENAI = "openai"  # Azure OpenAI
    CLAUDE = "claude"  # a Claude subscription, through Claude Code


class Environment(StrEnum):
    LOCAL = "local"
    PRODUCTION = "production"


class AuthMode(StrEnum):
    """How the app knows who calls it."""

    ALB = "alb"  # the signed token of an AWS Application Load Balancer
    DEV = "dev"  # the name that the request gives, without proof


class AuthSettings(BaseSettings):
    """Login. Read from ``DECKS_AUTH_*`` variables or from ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="DECKS_AUTH_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    mode: AuthMode = AuthMode.ALB
    dev_user: str = "dev"  # the user of a dev request that names none
    alb_arn: str | None = Field(
        default=None, pattern=r"^arn:aws[a-z-]*:elasticloadbalancing:[a-z0-9-]+:\d+:loadbalancer/"
    )
    issuer: str | None = None  # of the user pool
    client_id: str | None = None  # of the user pool client that the load balancer uses
    public_origin: str | None = None  # for example https://decks.example.com


class AzureOpenAISettings(BaseSettings):
    """Azure OpenAI connection. Read from ``AZURE_OPENAI_*`` variables or from ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="AZURE_OPENAI_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    endpoint: str
    api_key: SecretStr
    api_version: str
    deployment: str
    reviewer_deployment: str | None = None  # None: the reviewer uses `deployment` too
    api: Literal["chat_completions", "responses"] = "responses"
    reasoning_effort: Literal["none", "minimal", "low", "medium", "high", "xhigh"] | None = None


class ClaudeSettings(BaseSettings):
    """Claude models. Read from ``DECKS_CLAUDE_*`` variables or from ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="DECKS_CLAUDE_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # The token of `claude setup-token`. None: the login of the Claude CLI on this machine.
    oauth_token: SecretStr | None = Field(default=None, validation_alias="CLAUDE_CODE_OAUTH_TOKEN")
    model: str = "sonnet"
    reviewer_model: str | None = None  # None: the reviewer uses `model` too
    effort: Literal["low", "medium", "high", "xhigh", "max"] = "low"


class DatabaseSettings(BaseSettings):
    """PostgreSQL connection. Read from ``DECKS_DATABASE_*`` variables or from ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="DECKS_DATABASE_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    url: SecretStr  # postgresql+asyncpg://user:password@host:port/name


class S3Settings(BaseSettings):
    """S3 file storage. Read from ``DECKS_S3_*`` variables or from ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="DECKS_S3_",
        env_file=".env",
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        extra="ignore",
    )

    bucket: str = Field(min_length=1)
    prefix: str = ""  # one path of the bucket for all the keys of the app
    region: str | None = None
    # A server that is compatible with S3. None: AWS S3.
    endpoint_url: str | None = None
    # None: the default AWS credential chain, for example the IAM role of the machine.
    access_key_id: str | None = None
    secret_access_key: SecretStr | None = None

    @model_validator(mode="after")
    def _require_both_keys(self) -> Self:
        if (self.access_key_id is None) != (self.secret_access_key is None):
            raise ValueError("set both S3 access keys, or neither")  # noqa: TRY003
        return self


class Settings(BaseSettings):
    """Application settings. Read from ``DECKS_*`` variables or from ``.env``."""

    model_config = SettingsConfigDict(
        env_prefix="DECKS_", env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Where the uploaded pictures and the research files are
    storage_backend: StorageBackend = StorageBackend.LOCAL
    projects_root: Path = Path("projects")  # the folder of the local backend
    s3: S3Settings | None = None  # read only for the s3 backend
    database: DatabaseSettings = Field(default_factory=DatabaseSettings)
    # Production unless someone says otherwise, so that a missing value is the safe one.
    environment: Environment = Environment.PRODUCTION
    auth: AuthSettings = Field(default_factory=AuthSettings)
    max_turns: int = limits.TURN_MODEL_CALLS.value
    # Newest chat items that a turn loads from the session.
    history_limit: int = limits.HISTORY_ITEMS.value
    # Tokens of a new project
    token_budget: int = Field(default=limits.TOKEN_BUDGET.value, gt=0)
    upload_max_bytes: int = Field(default=limits.UPLOAD_BYTES.value, gt=0)
    # Pictures of one project
    upload_max_count: int = Field(default=limits.UPLOAD_COUNT.value, gt=0)
    # Tries of the writer for one slide
    writer_max_attempts: int = Field(default=limits.WRITER_ATTEMPTS.value, gt=0)
    # Slides that the writer makes at once
    writer_concurrency: int = Field(default=limits.WRITER_CONCURRENCY.value, gt=0)
    # A model looks at each slide that is written.
    reviewer_enabled: bool = True
    agent_backend: AgentBackend = AgentBackend.CLAUDE
    claude: ClaudeSettings = Field(default_factory=ClaudeSettings)
    azure: AzureOpenAISettings | None = None  # read only for the openai backend
    title: str = "Slide Deck Generator"
    cors_origins: list[str] = Field(default_factory=lambda: ["http://localhost:5173"])
    json_logs: bool = False

    def check_auth(self) -> None:
        """Refuse a login setup that is not safe or not complete. The HTTP app calls this."""
        auth = self.auth
        if auth.mode is AuthMode.DEV:
            if self.environment is not Environment.LOCAL:
                raise ValueError("DECKS_AUTH_MODE=dev needs DECKS_ENVIRONMENT=local")  # noqa: TRY003
            return
        required = ("alb_arn", "issuer", "client_id", "public_origin")
        missing = [f"DECKS_AUTH_{name.upper()}" for name in required if not getattr(auth, name)]
        if missing:
            raise ValueError(f"DECKS_AUTH_MODE=alb needs {', '.join(missing)}")  # noqa: TRY003

    @model_validator(mode="after")
    def _read_backend(self) -> Self:
        if self.agent_backend is AgentBackend.OPENAI:
            self.azure = self.azure or AzureOpenAISettings()
        return self

    @model_validator(mode="after")
    def _read_storage(self) -> Self:
        if self.storage_backend is StorageBackend.S3:
            self.s3 = self.s3 or S3Settings()
        return self
