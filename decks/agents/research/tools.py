from collections.abc import AsyncIterable

from pydantic_ai import Agent, BinaryContent, ModelRetry, RunContext, ToolFailed, UsageLimits
from pydantic_ai.common_tools.web_fetch import WebFetchLocalTool, WebFetchResult
from pydantic_ai.messages import AgentStreamEvent

from decks import limits
from decks.agents.context import ProjectContext
from decks.agents.research.events import ResearchEvents
from decks.agents.research.models import Research
from decks.agents.research.services import ResearchService


async def web_fetch(ctx: RunContext[ProjectContext], url: str) -> WebFetchResult:
    """Read the text of a web page. It cannot read a PDF or a picture."""
    fetch = WebFetchLocalTool(
        max_content_length=limits.RESEARCH_PAGE_CHARS.value,
        max_download_bytes=limits.RESEARCH_PAGE_BYTES.value,
        allow_local_urls=False,
        timeout=limits.RESEARCH_PAGE_SECONDS.value,
    )
    try:
        page = await fetch(url)
    except ModelRetry as error:
        # A retry counts to a limit that ends the research. A failure does not.
        raise ToolFailed(str(error)) from error
    # The length limit does not apply to a file, which could use up the token budget.
    if isinstance(page, BinaryContent):
        message = f"{url} is a {page.media_type} file. Fetch an HTML page instead."
        raise ToolFailed(message)
    return page


async def research_file(ctx: RunContext[ProjectContext]) -> str | None:
    notes = await ctx.deps.repos.research.find()
    return None if notes is None else notes.text


class ResearchTool:
    """The tool that hands a topic to the research agent."""

    def __init__(self, agent: Agent[ProjectContext, Research]) -> None:
        self._agent = agent

    async def research(self, ctx: RunContext[ProjectContext], topic: str) -> str:
        """Research a topic on the web and save the research file of the project.

        It takes some minutes and many tokens, and it replaces an earlier research file.

        Args:
            topic: The topic, with the links and the wishes of the user, in the user's language.
        """

        # The research is a run of its own: its events reach the client only through this run.
        async def forward(
            _: RunContext[ProjectContext], events: AsyncIterable[AgentStreamEvent]
        ) -> None:
            async for event in events:
                if (progress := ResearchEvents.progress_of(event)) is not None:
                    await ctx.emit(progress)

        async def run(task: str) -> Research:
            result = await self._agent.run(
                task,
                deps=ctx.deps,
                event_stream_handler=forward,
                usage_limits=UsageLimits(request_limit=limits.RESEARCH_TURNS.value),
                timeout=limits.RESEARCH_SECONDS.value,
            )
            return result.output

        await ResearchService(ctx.deps.repos.research).research(topic, run)
        return "Saved. The research file is in your state."
