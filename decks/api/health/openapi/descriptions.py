from typing import ClassVar

from decks.api.openapi import RouteDoc


class HealthDocs:
    READ: ClassVar[RouteDoc] = RouteDoc(
        "Check the process",
        "Return 200 when the process runs. It does not call the storage, a database or a model.",
    )
