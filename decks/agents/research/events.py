from pydantic_ai.messages import (
    AgentStreamEvent,
    FunctionToolCallEvent,
    NativeToolCallPart,
    PartEndEvent,
)
from pydantic_ai_harness.planning import PlanCreatedEvent, PlanStatusChangedEvent, TaskStatus

from decks import limits
from decks.agents.events import ToolProgressed
from decks.agents.models import ProgressAction


class ResearchEvents:
    """Say what an event of a research run is for the run that started it."""

    @classmethod
    def progress_of(cls, event: AgentStreamEvent) -> ToolProgressed | None:
        match event:
            case FunctionToolCallEvent(part=part) if part.tool_name == "web_fetch":
                return cls._progress("reading", part.args_as_dict().get("url"))
            # The end of the part: only then are its arguments complete.
            case PartEndEvent(part=NativeToolCallPart(tool_name="web_search") as part):
                return cls._progress("searching", part.args_as_dict().get("query"))
            case PlanCreatedEvent(item=item) | PlanStatusChangedEvent(item=item) if (
                item.status == TaskStatus.in_progress
            ):
                return cls._progress("step", item.active_form or item.content)
            case _:
                return None

    @staticmethod
    def _progress(action: ProgressAction, detail: object) -> ToolProgressed | None:
        if not isinstance(detail, str) or not detail:
            return None
        return ToolProgressed(action=action, detail=detail[: limits.PROGRESS_CHARS.value])
