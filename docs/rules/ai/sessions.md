# Sessions

A chat is one `Conversation` of Pydantic AI. A `ConversationStore` keeps it. Use a store of Pydantic AI or of the Harness, or write a repository that implements `ConversationStore`.

## Rules

- Load the conversation, run the agent with it, and save it, also when the run fails.
- Set `conversation.usage = RunUsage()` before a run, so that the limits and the counters count one turn.
- Limit what the model gets. Load only the newest entries, and shorten the tool outputs of earlier turns in a capability. Do not change what is stored.
- Lock the chat around a turn. A store must refuse a write from a stale copy.

## Example

Save also when the run fails.

```python
# Wrong: a failed run loses its messages and its usage.
async def turn(message: str, conversation: Conversation, ctx: TicketContext) -> None:
    conversation.usage = RunUsage()
    limits = UsageLimits(request_limit=MAX_REQUESTS)
    result = await agent.run(message, conversation=conversation, deps=ctx, usage_limits=limits)
    await store.save(result.conversation)


# Correct
async def turn(message: str, conversation: Conversation, ctx: TicketContext) -> None:
    conversation.usage = RunUsage()
    limits = UsageLimits(request_limit=MAX_REQUESTS)
    with capture_run_conversation() as captured:
        try:
            await agent.run(message, conversation=conversation, deps=ctx, usage_limits=limits)
        finally:
            if captured.conversation is not None:
                await store.save(captured.conversation)
```
