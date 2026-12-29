from dataclasses import dataclass
from urllib.parse import urlsplit

SAFE_METHODS = frozenset({"GET", "HEAD", "OPTIONS"})
LOOPBACK_HOSTS = frozenset({"localhost", "127.0.0.1", "::1"})


@dataclass(frozen=True)
class OriginPolicy:
    """Which pages may change data. This is the guard against cross-site request forgery."""

    allowed: frozenset[str]
    local: bool = False  # also each page of this machine, and a client that is not a browser

    def allows(self, method: str, origin: str | None) -> bool:
        if method in SAFE_METHODS or origin in self.allowed:
            return True
        if not self.local:
            return False
        if origin is None:
            return True
        try:
            return urlsplit(origin).hostname in LOOPBACK_HOSTS
        except ValueError:  # not a URL
            return False
