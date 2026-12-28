from pydantic_ai import Agent, FunctionToolset
from pydantic_ai.capabilities import WebSearch
from pydantic_ai.models import Model
from pydantic_ai_harness import Planning, WrapUpAtLimits

from decks import limits
from decks.agents.capabilities import TURN_CAPABILITIES, ProjectBudget
from decks.agents.context import ProjectContext
from decks.agents.research.models import Research
from decks.agents.research.prompts import ResearchPrompts
from decks.agents.research.tools import web_fetch


def build_research_agent(model: Model) -> Agent[ProjectContext, Research]:
    return Agent(
        model,
        name="research",
        deps_type=ProjectContext,
        instructions=ResearchPrompts().instructions(),
        output_type=Research,
        # The local tool: Claude Code has no native fetch in Pydantic AI.
        toolsets=[FunctionToolset([web_fetch])],
        retries={"tools": limits.RESEARCH_RETRIES.value},
        capabilities=[
            *TURN_CAPABILITIES,
            ProjectBudget(),
            Planning(),
            WebSearch(),
            # The model answers before its requests or its time run out, else the research is lost.
            WrapUpAtLimits(timeout_margin=limits.RESEARCH_WRAP_UP_SECONDS.value),
        ],
    )
