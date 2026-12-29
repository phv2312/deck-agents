from dataclasses import dataclass
from http import HTTPStatus

from decks.exceptions import AppError


@dataclass(eq=False)
class AuthError(AppError):
    pass


@dataclass(eq=False)
class NotAuthenticatedError(AuthError):
    TEMPLATE = "authentication is required"
    STATUS_CODE = HTTPStatus.UNAUTHORIZED


@dataclass(eq=False)
class CrossSiteRequestError(AuthError):
    TEMPLATE = "the request does not come from an allowed origin"
    STATUS_CODE = HTTPStatus.FORBIDDEN


@dataclass(eq=False)
class AuthKeyUnavailableError(AuthError):
    TEMPLATE = "the key that verifies the login is not available"
    STATUS_CODE = HTTPStatus.SERVICE_UNAVAILABLE
