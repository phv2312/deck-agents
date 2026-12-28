from datetime import date
from pathlib import Path

from decks.agents.research.models import Research
from decks.prompting.services import PromptTemplates

TEMPLATE_DIR = Path(__file__).parent / "templates"


class ResearchPrompts:
    def __init__(self, templates: PromptTemplates | None = None) -> None:
        self._templates = templates or PromptTemplates(TEMPLATE_DIR)

    def instructions(self) -> str:
        return self._templates.render("research.j2")

    def markdown(self, research: Research, *, accessed: date) -> str:
        return self._templates.render(
            "research.md.j2", research=research, accessed=accessed.isoformat()
        )
