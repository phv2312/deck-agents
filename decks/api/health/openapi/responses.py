from http import HTTPStatus
from typing import ClassVar

from decks.api.health.openapi.examples import HealthExamples
from decks.api.openapi import ExampleResponse, Responses


class HealthResponses:
    READ: ClassVar[Responses] = {
        HTTPStatus.OK: ExampleResponse(HealthExamples.ONE).to_openapi(),
    }
