# Tools

A tool is a function that the model can call. The model reads its name, its docstring, and the schema of its arguments. A tool that needs the context takes `RunContext[ContextT]` as its first argument.

```python
async def close_ticket(ctx: RunContext[TicketContext], reason: CloseReason) -> str:
    """Close the ticket. The customer gets an email.

    Args:
        reason: Why the ticket is closed.
    """
    await TicketService.from_context(ctx.deps).close(reason)
    return "closed"


REPLY_TOOLS = (close_ticket,)
```

## Write a tool

- Add it to the tool tuple of the feature. The factory puts the tuple in a `FunctionToolset`.
- Set `sequential=True` when a tool changes state, or needs the result of the tool before it. By default, the tools of one answer run at the same time.
- A tool is an entry point, so it is exempt from [oop.md](../python/oop.md). Keep it thin: the logic goes in a service.

## Arguments and results

- Use a `Literal`, a `StrEnum`, or a model for a choice or a structure. Then the schema has the allowed values.
- Give an argument `None` as a type when the model can leave it empty.
- Return short text or JSON. Each result stays in the history and costs tokens in later calls. Cap a result that can be large.

```python
# Wrong: the model must guess the allowed values.
async def set_priority(ctx: RunContext[TicketContext], priority: str) -> str: ...


# Correct: the schema has the allowed values.
async def set_priority(
    ctx: RunContext[TicketContext], priority: Literal["low", "normal", "high"]
) -> str: ...
```

## Pictures

The model can look at a picture and correct its own work. Give a picture as `BinaryImage`, in the prompt of a run or in the result of a tool. Make it small first, because it costs tokens in each later call.

```python
async def view_page(ctx: RunContext[TicketContext]) -> BinaryImage:
    """Look at the page as the customer sees it."""
    png = await PageService.from_context(ctx.deps).screenshot()
    return BinaryImage(png, media_type="image/png")
```

## Docstrings are for the model

- Say what the tool does, and its cost or side effect.
- Write implementation notes in a comment, not in the docstring.

## Failures

- Raise a typed error. Do not catch an error to return text. An output function is different: see [agents.md](./agents.md#a-run-that-must-save-its-result).
- One capability turns errors into `ToolFailed`. See [capabilities.md](./capabilities.md#two-capabilities-that-most-apps-need). It gives the model the message of each error that the input of the model caused. For another error it logs, and gives a generic text. Its message can hold internal data.
- Write the message of an error for the model: what was wrong, and what is allowed.
- Add this capability to each agent that has tools.

```python
# Wrong: the model reads internal data, and the run sees a success.
async def read_order(ctx: RunContext[TicketContext], order_id: str) -> str:
    try:
        order = await OrderService.from_context(ctx.deps).get(order_id)
    except Exception as error:
        return f"error: {error}"
    return order.model_dump_json()


# Correct: the error goes up, and one capability decides what the model reads.
async def read_order(ctx: RunContext[TicketContext], order_id: str) -> str:
    order = await OrderService.from_context(ctx.deps).get(order_id)
    return order.model_dump_json()
```

## Cancel and concurrency

- A cancel can stop a tool at each `await`. Make each change atomic, for example one write of a whole file.
- When runs can change one record at the same time, lock it for the read and the write.

## Checklist

- [ ] Does the docstring tell the model the cost and the side effects?
- [ ] Is the toolset sequential when its tools change state?
- [ ] Is each result short?
- [ ] Is each change safe under a cancel and a second writer?
