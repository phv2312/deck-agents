# AI rules

These rules are for code that runs LLM agents. They build on the [Python rules](../python/README.md). The agents are [Pydantic AI](https://ai.pydantic.dev) agents. Use what Pydantic AI and its Harness give before you write your own.

| Rule | Apply it when |
|---|---|
| [sdk.md](./sdk.md) | You write your first agent, or you need a feature and do not know which part gives it. |
| [agents.md](./agents.md) | You add an agent, or you change a model, a limit, or how a run fails. |
| [capabilities.md](./capabilities.md) | You add behavior around a model request, a tool call, or a run. |
| [context.md](./context.md) | You change the context of a run. |
| [tools.md](./tools.md) | You add a tool, or you change how a tool reports a failure. |
| [subagents.md](./subagents.md) | An agent gives a task to another agent. |
| [streaming.md](./streaming.md) | You send the progress of a run to a client. |
| [sessions.md](./sessions.md) | You keep the history of a chat. |

The contract of a stream is in [api-contract.md](../common/api-contract.md).

## Layout

```
<app>/agents/
  llm.py           # builds the models
  capabilities.py  # what several agents do around a run
  runner.py        # runs one chat turn
  context.py       # the context of a run
  events.py        # custom events and their client form
  models.py        # the events that the client gets
  exceptions.py    # the errors of a run and of a tool
  <feature>/       # factories.py, tools.py, services/, templates/
```

## Layer direction

```
entry point  →  runner, services  →  factories, tools  →  services  →  repositories, models
```

- Models, storages, settings, and limits do not import `pydantic_ai`.
- A tool calls services. A service never imports a tool or the runner.
- The run context is a leaf. See [context.md](./context.md).
- Enforce these rules with import-linter. See [tooling.md](../python/tooling.md).

## Tests

- No automated test calls a real model. Set `pydantic_ai.models.ALLOW_MODEL_REQUESTS = False` in `conftest.py`.
- Give the agent a `FunctionModel` that answers from a script, or a `TestModel`.
- A test that calls a real model has its own marker, and it runs only when a person asks. It allows the call with `override_allow_model_requests(True)`.

## Checks

Run the checks of the [Python rules](../python/README.md). `uv run lint-imports` checks the import rules above.
