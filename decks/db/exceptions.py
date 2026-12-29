from dataclasses import dataclass
from http import HTTPStatus

from decks.exceptions import AppError


@dataclass(eq=False)
class DatabaseUnavailableError(AppError):
    TEMPLATE = "the database is not available"
    STATUS_CODE = HTTPStatus.SERVICE_UNAVAILABLE
