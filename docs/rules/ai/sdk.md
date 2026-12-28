# Use Pydantic AI and its Harness

This file shows how the parts fit together, and where to look before you write your own. Each part has its own rule file for the details.

The examples use a support desk. They omit imports. They fit `pydantic-ai-slim` 2.84 and `pydantic-ai-harness` 1.0. For other versions, read the README files in the installed packages.

## The parts

| Part | Pydantic AI name | Where it lives | Rule |
|---|---|---|---|
| Agent | `Agent` | `factories.py` | [agents.md](./agents.md) |
| Run | `run`, `run_stream_events` | `runner.py` | [agents.md](./agents.md) |
| Tool | `FunctionToolset` | `tools.py` | [tools.md](./tools.md) |
| State of a run | `RunContext[ContextT]` | `context.py` | [context.md](./context.md) |
| Behavior around a run | `AbstractCapability` | `capabilities.py` | [capabilities.md](./capabilities.md) |
| Sub-agent | `SubAgents` (Harness) | `factories.py` | [subagents.md](./subagents.md) |
| Chat history | `Conversation`, `ConversationStore` | a repository | [sessions.md](./sessions.md) |
| Prompt | `instructions` | `templates/` | [templates.md](../python/templates.md) |

One run goes like this: the run service creates a context and runs the agent with it. The model calls tools. The tools write their results through the context. When the result must be saved, the run service reads it from the output of the save function, or through the context. It does not read it from the reply text.

## One agent from end to end

```python
def build_reply_agent(model: Model) -> Agent[TicketContext, str]:
    return Agent(
        model,
        name="reply",
        deps_type=TicketContext,
        instructions=ReplyPrompts().write_for,
        toolsets=[FunctionToolset(REPLY_TOOLS, sequential=True)],
        capabilities=[RunErrors(), ToolErrors()],
    )


class SupportRunner:
    def __init__(self, agent: Agent[TicketContext, str]) -> None:
        self._agent = agent

    async def reply(self, ctx: TicketContext, message: str) -> str:
        limits = UsageLimits(request_limit=MAX_REQUESTS)
        result = await self._agent.run(message, deps=ctx, usage_limits=limits)
        return result.output
```

## Harness: look here first

Before you write one of these behaviors, read the README of the capability in `pydantic_ai_harness/<name>/` of the installed package. When it does not fit, write a capability of your own.

| You need | Look at |
|---|---|
| Delegate a task to another agent. | `sub_agents` |
| Stop an agent that repeats itself. | `detect_loops` |
| Keep the history inside the context window. | `compaction` |
| Keep a large tool output out of the history. | `tool_output_limits` |
| Limit the calls of a tool in one run. | `tool_budgets` |
| Limit the cost over many runs. | `spend_limits` |
| Send the error of a tool that you do not control to the model. | `report_tool_errors` |
| Recover a run that stopped in the middle. | `step_persistence` |
| Store a chat in SQLite, PostgreSQL, or MongoDB. | `conversation_store` |

- Pin the versions of `pydantic-ai-slim` and `pydantic-ai-harness`. Read the changelog before you change a pin.

## Checklist

- [ ] Did you check the Harness before you wrote your own capability?
- [ ] Does the Container build each model and each agent one time?
- [ ] Does each run have a limit of model requests?
- [ ] Does the run service read a saved result from the code that saved it, not from the reply text?
