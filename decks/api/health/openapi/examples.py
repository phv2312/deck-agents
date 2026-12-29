from pathlib import Path
from typing import ClassVar

from decks.api.health.payloads import HealthResponse

EXAMPLES = Path(__file__).parent / "examples"


class HealthExamples:
    ONE: ClassVar[HealthResponse] = HealthResponse.model_validate_json(
        (EXAMPLES / "health.json").read_text()
    )
