from pathlib import Path

from decks.prompting.services import PromptTemplates

TEMPLATE_DIR = Path(__file__).parent / "templates"


class InterviewPrompts:
    def __init__(self, templates: PromptTemplates | None = None) -> None:
        self._templates = templates or PromptTemplates(TEMPLATE_DIR)

    def interview(self, *, state: str, uploads: str, can_research: bool = True) -> str:
        return self._templates.render(
            "interview.j2", state=state, uploads=uploads, can_research=can_research
        )
