# Run Context

The run context gives the tools of one run their collaborators. The model does not see it. A tool reads it as `ctx.deps`.

```python
@dataclass
class TicketContext:
    ticket_id: str
    tickets: TicketRepository
    replies: int = 0

    def count_reply(self) -> None:
        self.replies += 1
```

## Rules

- Create a new context for each run that the app starts. A sub-agent shares the context of its parent. See [subagents.md](./subagents.md#context).
- Put shared collaborators and the state of one run in it. Do not put settings, clients, or secrets in it.
- Change a counter only through a method of the context, not by an assignment in a tool.
- When a run must change one item only, put the id of the item in the context, not in the arguments of a tool. A sub-agent is the exception.
- The context is a leaf: it imports no tool or factory. An import-linter contract checks this. For a collaborator that it cannot import, use a `Protocol`.
- A service never takes the whole context. See [dependency-injection.md](../python/dependency-injection.md#least-privilege).

## Examples

Do not put settings or clients in the context.

```python
# Wrong: each tool can now read secrets and call the service directly.
@dataclass
class TicketContext:
    settings: Settings
    mail_client: MailClient


# Correct: the context has only what the tools use.
@dataclass
class TicketContext:
    ticket_id: str
    tickets: TicketRepository
```

Do not let the model choose the item when the run is for one item.

```python
# Wrong: the model can give the id of another ticket.
async def close_ticket(ctx: RunContext[TicketContext], ticket_id: str) -> str:
    await TicketService.from_context(ctx.deps).close(ticket_id)
    return "closed"


# Correct
async def close_ticket(ctx: RunContext[TicketContext]) -> str:
    await TicketService.from_context(ctx.deps).close(ctx.deps.ticket_id)
    return "closed"
```

## Checklist

- [ ] Is the context new for each run that the app starts?
- [ ] Is it free of settings, clients, and secrets?
- [ ] Does it import no tool and no factory?
