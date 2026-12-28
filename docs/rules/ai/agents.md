# Agents and Models

This file tells how to build an agent, limit its runs, and report its failures. For behavior around a run, see [capabilities.md](./capabilities.md).

## Agents

- Write one factory for each agent: `build_<name>_agent(model, ...)`, in `factories.py` of the feature. It returns a `pydantic_ai.Agent`.
- Build each agent one time, in the Container. All runs share it. An agent holds nothing of one run.
- For instructions that need values of the run, give `instructions` an async function of `RunContext`. See [templates.md](../python/templates.md) for the prompts.
- Give state that changes during a chat with `@agent.state`, not in the instructions. Set `authority` to the person who wrote the text.
- Set `output_type` to a pydantic model when the caller needs structured data. Do not parse the text.

## A run that must save its result

Make the save function the output of the agent. Then the run succeeds only when the save succeeds, and a text reply cannot end it with nothing saved.

```python
async def save_refund(ctx: RunContext[TicketContext], amount: int) -> str:
    """Refund the customer of this ticket."""
    try:
        return await RefundService.from_context(ctx.deps).save(amount)
    except RefundTooHighError as error:
        raise ModelRetry(str(error)) from error


def build_refund_agent(model: Model) -> Agent[TicketContext, str]:
    return Agent(
        model,
        name="refund",
        deps_type=TicketContext,
        output_type=ToolOutput(save_refund, name="save_refund"),
        retries={"output": MAX_SAVE_TRIES - 1},
    )
```

Do not give the save function as a normal tool when the run must save.

```python
# Wrong: the model can answer with text, and the run ends with nothing saved.
agent = Agent(model, deps_type=TicketContext, tools=[save_refund])

# Correct: the run succeeds only when the save succeeds.
agent = Agent(model, deps_type=TicketContext, output_type=ToolOutput(save_refund))
```

- Raise `ModelRetry` for each error that the model can correct. The capability for [tool errors](./tools.md#failures) does not cover an output function, so another error ends the run.
- The return value of the function is `result.output`.

Use `ToolOutput` also for a tool that ends the turn, for example a question to the user.

## Limits

- Set `usage_limits=UsageLimits(request_limit=...)` on each run.
- Set a limit for each unit of work too, when one unit can start many runs.
- Set `max_concurrency` on an agent when many runs of it can start at once.
- Give each limit a name, in one place.

## Models

One class builds the models. Only the Container calls it. No other code knows the model service, so a test can give each agent a model of its own.

## Failures

- A capability turns the errors of Pydantic AI and of the provider into errors of the app. A caller does not catch an error of a client library. For the exceptions, see [capabilities.md](./capabilities.md#two-capabilities-that-most-apps-need).
- Keep two kinds apart: a failure that is permanent, and a failure that can pass.
- Do not trust the reply of the model. Check the result in code, and raise `ModelRetry` to ask again. Limit the tries.
- A run that stops at its limit can still have saved a result. Read it before you decide that the run failed.
- Use `capture_run_conversation` to keep the messages and the usage of a run that failed.

## Cost

- Record the tokens of each run, also of a failed run.
- A run that can outlive its caller records its own tokens, after each model request.
- Know the scope of each counter. Create a new counter for each unit of work.

## Traces

Pydantic AI does not export traces until you turn instrumentation on. Turn it on only on purpose, and decide whether the content of messages can leave the process. A server or a CLI that must not print a banner or ask for new versions sets `PYDANTIC_AI_NO_BANNER` and `PYDANTIC_AI_NO_VERSION_CHECK`.

## Checklist

- [ ] Does the Container build each agent one time?
- [ ] Does a run that must save use the save function as its output?
- [ ] Does each run have a request limit?
- [ ] Do callers see only errors of the app?
- [ ] Are the tokens of failed runs recorded?
