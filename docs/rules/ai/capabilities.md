# Capabilities

A capability is a class that adds behavior around a run. It subclasses `AbstractCapability` and overrides hooks. Pydantic AI and its Harness give many capabilities, so look at [sdk.md](./sdk.md#harness-look-here-first) before you write one.

## When to write one

| The behavior | Put it in |
|---|---|
| The model decides when it happens. | A tool. See [tools.md](./tools.md). |
| It happens around each model request, tool call, or run. | A capability. |
| It happens one time, for one caller. | The caller, for example the runner. |

## Select the hook

| You want to | Hook |
|---|---|
| Change what one model request gets. | `before_model_request` |
| Rewrite the history for the rest of the run. | `process_history` |
| Stop a model request, for example at a budget. | `before_model_request` |
| Act on each attempt of a model request. | `prepare_model_request` |
| Log or time a model request. | `wrap_model_request` |
| Hide or change function tools for one step. | `prepare_tools` |
| Hide or change output tools for one step. | `prepare_output_tools` |
| Log or time a tool call. | `wrap_tool_execute` |
| See a tool call with arguments that are not valid. | `on_tool_validate_error` |
| Change the result of a tool. | `after_tool_execute` |
| Change the error of a tool. | `on_tool_execute_error` |
| Change the error of a run. | `on_run_error` |

- What `process_history` returns replaces the history of the run. Use it only when later requests must see the change.
- When a request is tried again, `before_model_request` and `wrap_model_request` run one time for all tries.
- A tool call with arguments that are not valid does not reach `wrap_tool_execute`.
- The tool hooks do not run for an output function. Its hooks have `output` in the name.
- Read the docstring of a hook before you use it. It tells what the hook can raise.

## State

One instance of a capability serves all runs of an agent. Do not keep the state of one run in a field. Keep it in a `CapabilityState`, which lives on the run. Override `for_run` only when the configuration depends on the run.

```python
# Wrong: all runs share this counter, so one run stops another.
@dataclass
class RequestCap(AbstractCapability[object]):
    limit: int
    requests: int = 0

    async def before_model_request(
        self, ctx: RunContext[object], request_context: ModelRequestContext
    ) -> ModelRequestContext:
        self.requests += 1
        if self.requests > self.limit:
            raise RequestLimitError(self.limit)
        return request_context


# Correct: each run has its own counter.
@dataclass
class RequestCap(AbstractCapability[object]):
    limit: int

    @dataclass
    class Count:
        requests: int = 0

    count: ClassVar[CapabilityState[Count]] = CapabilityState(Count)

    async def before_model_request(
        self, ctx: RunContext[object], request_context: ModelRequestContext
    ) -> ModelRequestContext:
        count = self.count(ctx)
        count.requests += 1
        if count.requests > self.limit:
            raise RequestLimitError(self.limit)
        return request_context
```

The example shows state only. For a limit of requests, use `UsageLimits`.

## Order

The first capability in the list is the outermost layer.

- `before_` hooks and `process_history` run in list order.
- `after_` hooks and `on_..._error` hooks run in reverse order.
- A `wrap_` hook of the first capability contains the `wrap_` hooks of the others.
- When an `on_..._error` hook returns a value, the run recovers, and the hooks after it do not run.
- A capability that you give to one run is inside the capabilities of the agent.
- `get_ordering` has priority over the list order.

When a capability must have a fixed position, declare it with `get_ordering`. Do not depend on each caller to list it correctly.

## Two capabilities that most apps need

`ToolErrors` tells the model why a tool failed. `ToolInputError` is the base class of the errors that the model can correct. Do not use the base class of all errors of the app: the message of another error can hold internal data.

```python
class ToolErrors(AbstractCapability[object]):
    async def on_tool_execute_error(
        self,
        ctx: RunContext[object],
        *,
        call: ToolCallPart,
        tool_def: ToolDefinition,
        args: ValidatedToolArgs,
        error: Exception,
    ) -> Any:
        if isinstance(error, (UsageLimitExceeded, UserError, RunCancelled)):
            raise error  # these must end the run
        if isinstance(error, ToolInputError):
            raise ToolFailed(str(error)) from error
        logger.error("tool_failed", exc_info=error)
        raise ToolFailed("The tool failed because of an internal error.") from error
```

`RunErrors` turns the errors of a run into errors of the app. The message is fixed, because the message of a provider can hold internal data. The cause stays on the error for the log. Put it first in the list, so that the other capabilities see the original error.

```python
class RunErrors(AbstractCapability[object]):
    async def on_run_error(
        self, ctx: RunContext[object], *, error: BaseException
    ) -> AgentRunResult[Any]:
        if isinstance(error, TRANSIENT_MODEL_ERRORS):
            raise RunUnavailableError("The model service is not available.") from error
        if isinstance(error, AgentRunError):
            raise RunFailedError("The run failed.") from error
        raise error
```

- Some errors of Pydantic AI still reach the caller: a cancel (`RunCancelled`), a run timeout (`RunTimedOut`), a full queue (`ConcurrencyLimitExceeded`), and an error from `before_run`. The runner handles them.
- Do not add `RunErrors` to a sub-agent. See [subagents.md](./subagents.md#declare).

## Checklist

- [ ] Did you check the Harness first?
- [ ] Is the hook the narrowest one that does the job?
- [ ] Is the instance free of the state of one run?
- [ ] Does the order of the list give the behavior that you want?
- [ ] Is the text of an error safe for the model and for the client?
