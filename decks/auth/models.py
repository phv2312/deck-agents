from dataclasses import dataclass


@dataclass(frozen=True)
class User:
    id: str  # the owner id of the projects of this user


@dataclass(frozen=True)
class Credentials:
    """What a request shows about its caller. Each mode reads only its own values."""

    alb_token: str | None = None
    dev_user: str | None = None
