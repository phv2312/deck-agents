# Streaming

A chat turn sends its progress to the client as events. The rules of the stream (the error event and the last event) are in [api-contract.md](../common/api-contract.md).

## Events

- The events are pydantic models with a `type` field, joined in one union in `models.py`. The client depends only on these.
- Never send a Pydantic AI type to a caller. One class in `events.py` turns them into events of the app.
- A tool event has the name of the tool only. Its arguments and result can hold internal data.
- A tool that must tell the client more calls `ctx.emit` with a `CustomEvent`. A service does not emit.

## The turn

- The runner starts the turn as a task. The task reads `run_stream_events` and sends the events of the app into a memory stream, which the caller reads.
- The task never raises into the stream. It emits an error event, stores the usage, sends the last event, and closes the stream.
- When the reader stops early, the runner cancels the task. It waits for it in a shielded scope with a time limit.
- Keep a reference to each task, so that the garbage collector does not take it.

## Lock

The runner does not lock. The caller locks the chat before it starts a turn, and refuses a second turn. A lock in memory needs one worker process.

## Checklist

- [ ] Does the client get only events of the app?
- [ ] Does each stream end with the last event, also after a failure?
- [ ] Is the usage stored when the reader leaves early?
