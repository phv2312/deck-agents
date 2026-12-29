import re
import time
from typing import Any, Protocol

import httpx
import jwt
import structlog
from cryptography.hazmat.primitives.asymmetric.ec import EllipticCurvePublicKey
from cryptography.hazmat.primitives.serialization import load_pem_public_key

from decks import limits
from decks.auth.exceptions import AuthKeyUnavailableError, NotAuthenticatedError
from decks.auth.models import Credentials, User

logger = structlog.get_logger()

ALB_ALGORITHM = "ES256"
# The id goes into the URL of the key, so nothing but a UUID passes.
KEY_ID = re.compile(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}")
DEV_USER = re.compile(r"[A-Za-z0-9._-]{1,64}")


class Authenticator(Protocol):
    async def authenticate(self, credentials: Credentials) -> User:
        """Return the caller. Raise ``NotAuthenticatedError`` for a caller that is not proven."""
        ...


class DevAuthenticator:
    """Trust the name that the request gives. For a local machine only."""

    def __init__(self, default_user: str) -> None:
        self._default_user = default_user

    async def authenticate(self, credentials: Credentials) -> User:
        name = self._default_user if credentials.dev_user is None else credentials.dev_user
        if not DEV_USER.fullmatch(name):
            raise NotAuthenticatedError
        return self.user_of(name)

    @staticmethod
    def user_of(name: str) -> User:
        # The prefix keeps a dev user apart from each user of a real login.
        return User(f"dev:{name}")


class AlbAuthenticator:
    """Verify the token that an AWS Application Load Balancer adds after a login.

    https://docs.aws.amazon.com/elasticloadbalancing/latest/application/listener-authenticate-users.html
    The segments of the token are base64url with padding. PyJWT verifies them as they are.
    """

    def __init__(
        self, http: httpx.AsyncClient, *, alb_arn: str, issuer: str, client_id: str
    ) -> None:
        self._http = http
        self._expected = {"signer": alb_arn, "iss": issuer, "client": client_id}
        region = alb_arn.split(":")[3]
        self._key_url = f"https://public-keys.auth.elb.{region}.amazonaws.com/"
        self._keys: dict[str, EllipticCurvePublicKey] = {}

    async def authenticate(self, credentials: Credentials) -> User:
        token = credentials.alb_token
        if not token:
            raise NotAuthenticatedError
        try:
            header = jwt.get_unverified_header(token)
            # Before the key request: a token of another load balancer must not cause one.
            key = await self._key(self._checked_key_id(header))
            claims = jwt.decode(token, key, algorithms=[ALB_ALGORITHM])
        except jwt.InvalidTokenError as error:
            raise self._refused(type(error).__name__) from error
        subject = claims.get("sub")
        if not isinstance(subject, str) or not subject:
            raise self._refused("no_subject")
        return User(subject)

    def _checked_key_id(self, header: dict[str, Any]) -> str:
        """The key id of a header that names this load balancer and is not expired."""
        if header.get("alg") != ALB_ALGORITHM:
            raise self._refused("algorithm")
        for field, expected in self._expected.items():
            if header.get(field) != expected:
                raise self._refused(field)
        # The load balancer puts `exp` in the header, where PyJWT does not look.
        expires = header.get("exp")
        if not isinstance(expires, int | float) or expires <= time.time():
            raise self._refused("expired")
        key_id = header.get("kid")
        if not isinstance(key_id, str) or not KEY_ID.fullmatch(key_id):
            raise self._refused("key_id")
        return key_id

    async def _key(self, key_id: str) -> EllipticCurvePublicKey:
        if key_id in self._keys:
            return self._keys[key_id]
        try:
            response = await self._http.get(self._key_url + key_id)
            if response.is_client_error:
                raise self._refused("unknown_key")
            response.raise_for_status()
            key = load_pem_public_key(response.content)
        except (httpx.HTTPError, ValueError) as error:
            logger.warning("auth_key_failed", error=type(error).__name__)
            raise AuthKeyUnavailableError from error
        if not isinstance(key, EllipticCurvePublicKey):
            raise AuthKeyUnavailableError
        if len(self._keys) >= limits.AUTH_KEYS.value:
            self._keys.clear()
        self._keys[key_id] = key
        return key

    @staticmethod
    def _refused(reason: str) -> NotAuthenticatedError:
        logger.info("auth_refused", reason=reason)
        return NotAuthenticatedError()
