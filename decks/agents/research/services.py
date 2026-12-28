import asyncio
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime

from decks import limits
from decks.agents.exceptions import ModelRunError, ModelUnavailableError, ResearchFailedError
from decks.agents.research.models import Research
from decks.agents.research.prompts import ResearchPrompts
from decks.models.research import ResearchNotes
from decks.repos import ResearchRepository

CUT_NOTE = "\n\n[The file is cut here.]"


class ResearchService:
    def __init__(
        self, research: ResearchRepository, *, prompts: ResearchPrompts | None = None
    ) -> None:
        self._research = research
        self._prompts = prompts or ResearchPrompts()

    async def research(self, topic: str, run: Callable[[str], Awaitable[Research]]) -> None:
        """Run the research of ``topic`` and save its file."""
        try:
            async with asyncio.timeout(limits.RESEARCH_SECONDS.value):
                result = await run(topic)
        except (TimeoutError, ModelRunError, ModelUnavailableError) as error:
            raise ResearchFailedError(reason=type(error).__name__) from error

        text = self._prompts.markdown(result, accessed=datetime.now(UTC).date())
        if len(text) > limits.RESEARCH_CHARS.value:
            text = text[: limits.RESEARCH_CHARS.value - len(CUT_NOTE)] + CUT_NOTE
        await self._research.save(ResearchNotes(text))
