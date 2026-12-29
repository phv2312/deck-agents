from sqlalchemy import Dialect
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.types import TypeDecorator


class Document(TypeDecorator[object]):
    """A JSON document. PostgreSQL rejects the NUL character in JSONB, so it is removed."""

    impl = JSONB
    cache_ok = True

    def process_bind_param(self, value: object, dialect: Dialect) -> object:
        return self._without_nul(value)

    def _without_nul(self, value: object) -> object:
        match value:
            case str():
                return value.replace("\x00", "")
            case list():
                return [self._without_nul(item) for item in value]
            case dict():
                return {self._without_nul(k): self._without_nul(v) for k, v in value.items()}
            case _:
                return value
