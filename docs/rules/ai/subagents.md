# Sub-agents

An agent can give a task to another agent, which works in its own run with its own history. Use the `SubAgents` capability of the Harness. Do not write your own queue for this.

Use a sub-agent when a task needs its own context or its own tools, or when many tasks can run at once. When the steps are known before the run, call the agents from code.

```python
def build_desk_agent(
    model: Model, researcher: Agent[TicketContext, str]
) -> Agent[TicketContext, str]:
    helpers = SubAgents(
        agents=[
            SubAgent(
                researcher,
                name="researcher",
                description="Finds the facts about one question of the customer.",
                usage_limits=UsageLimits(request_limit=RESEARCH_REQUESTS),
                timeout=RESEARCH_SECONDS,
            )
        ],
        forward_usage=False,
        task_control=TaskControl(auto_background_after=FOREGROUND_SECONDS),
    )
    return Agent(model, name="desk", deps_type=TicketContext, capabilities=[helpers])
```

## Declare

- The sub-agent does not see the chat of the parent. Tell the parent to write each task so that it is complete by itself.
- Give each `SubAgent` a `name` and a `description`. The parent selects by them.
- Set `usage_limits` and `timeout` on each `SubAgent`. The `timeout` includes the wait for a free `max_concurrency` slot, so allow for the queue.
- With `TaskControl`, a sub-agent can ask its parent a question. Set `can_ask_questions=False` when it must work alone.
- Set `max_concurrency` on the agent of the sub-agent when many tasks can run at once.
- Without `TaskControl`, an error of a sub-agent ends the run of the parent. Set `contain_errors=True` when the parent must continue.
- Do not give a sub-agent a capability that changes the errors of a run, such as [`RunErrors`](./capabilities.md#two-capabilities-that-most-apps-need). `SubAgents` reads the errors of Pydantic AI. Without them, a sub-agent at its limit looks like a crash, and it can end the run of the parent.

The parent model makes this call. Your instructions must lead it to the second form.

```python
# Wrong: the sub-agent does not see the chat, so it cannot know what "it" is.
delegate_task("researcher", "Check if it can still be returned.")

# Correct: the task is complete by itself.
delegate_task(
    "researcher",
    "Order o-17 was delivered on 2 March. Can the customer still return it? "
    "Answer yes or no, and give the rule.",
)
```

## Context

A sub-agent gets the same `deps` object as its parent, and tasks that run at once share it.

- Write the id of the item in the task text. The tool of the sub-agent takes it as an argument, and checks it.
- Do not keep the state of one task in the context, for example a counter.

## Usage

By default, a sub-agent adds its usage to the run of the parent, and the limits of the parent apply to all. Set `forward_usage=False` when each sub-agent counts and stores its own tokens. You must do this when a task can outlive the run of the parent.

## Background tasks

With `TaskControl`, a long task continues in the background, and the parent can steer or cancel it. When a task must outlive the run that started it, the app owns the tasks:

- Create one `DelegationTasks` in the Container. Keep `opened()` open as long as the app.
- Run the parent inside `tasks.bind()`.
- Add `DelegationReports(tasks, conversation_id=...)` to the run, so that the parent gets the reports of the tasks that ended. Set `priority="asap"` to put waiting reports in the first model request. By default, they arrive later in the run.
- A cancel of the parent run stops a task that it still waits for. It does not stop a task in the background. Give the user a way to stop these tasks.
- A task keeps the context of the run that started it. Do not give it a collaborator that closes with that run.
- A task runs in one process, and a restart stops it. With `DelegationTasks(directory=...)`, the tasks are saved: a stopped task loads as cancelled, and the parent can resume it. For work that must continue by itself after a restart, use a durable workflow engine.

## Checklist

- [ ] Does each sub-agent have a request limit and a timeout?
- [ ] Are the tokens of each task stored, also after the parent run ends?
- [ ] Can the user stop a background task?
- [ ] Is the state of the app correct after a restart that lost tasks?
