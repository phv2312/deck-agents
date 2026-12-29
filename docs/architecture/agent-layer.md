[← Architecture](README.md)

# Agent layer

The agent layer turns a chat into a plan, and then a plan into a deck. The agents are Pydantic AI agents. They run on Claude or on Azure OpenAI. The code is in `decks/agents/`.

## How it works

A user starts with a rough idea. That is not enough to make good slides. Thus the **interview agent** first asks questions and writes a **plan**: the audience, the theme, and one outline for each slide. When the topic needs facts from the web, it first starts a [research](#research).

The user reads the plan and approves it. This is the point of control: no deck is built from a plan without approval.

Then the user asks for the deck, and the **deck agent** takes over. It reads the same chat history, so the user does not repeat anything. It directs the writers ([orchestration](orchestration.md)). A **slide writer** writes the HTML of each slide, and a **slide reviewer** judges it. See [review](review.md). See [deck generation](deck-generation.md).

Later, the user can want to change only one table or one text. A chat turn is too much for that. A small **element editor** changes only that element, outside the chat.

## Overview

### From chat to deck

`ProjectRunner` receives each chat message and selects the agent from the [phase](#phases) of the project.

```mermaid
flowchart LR
    Runner[ProjectRunner] --> Interview[Interview agent]
    Runner --> Deck[Deck agent]
    Interview -->|writes| Plan[(Plan)]
    Plan -->|read by| Deck
    Deck -->|delegate_task, message_task| Writer[Slide writers]
    Writer -->|reports| Deck
    Writer -.-> Reviewer[SlideReviewer]
    Writer -->|save_slide| Built[(Deck)]
```

### Research

```mermaid
sequenceDiagram
    participant I as Interview agent
    participant R as Research agent
    participant F as research.md
    I->>R: research(topic)
    R->>R: plan, search and read pages
    R-->>F: the result
    F-->>I: state of the agent
    I->>I: ask the user, then write the plan
```

`research` is a tool of the interview agent. `ResearchService` runs the research agent and saves one file, `research.md`. A new research replaces the file. The tool runs at most one time in a turn. The deck agent reads the same file. A model without web search has no `research` tool.

- The research agent plans, searches the web and reads text pages. It has a limit of model requests and a time limit. Near a limit, the agent stops the search and writes the result from what it has.
- A page that does not load is a failed call, and the research continues.
- The file holds text from web pages. Thus it is a state of the interview agent with no authority.
- A slide of the plan can cite the file: its `content.source` holds a URL of the file. Then each number of the slide must be in the file. The tools of the two agents check this, also for animation steps. A change of a slide is checked only for the numbers that it adds. A change that the user makes is not checked. One digit alone and the time of an animation step are not checked.
- The check does not prove that the number is correct, or that the file matches its source.
- The tokens of the research count in the [token budget](#token-budget).
- Between `tool_started` and `tool_finished`, the client gets `tool_progress` events: a web search, a page that the agent reads, or the plan step that starts. The chat shows the newest one. The history does not keep them.
- The research agent is a run of its own. `ResearchTool` reads its events, `ResearchEvents` selects them, and `ctx.emit` sends them into the turn.

### Changes outside the chat

The user can also change a built deck directly.

```mermaid
flowchart LR
    API[HTTP API] -->|save a slide| Built[(Deck)]
    API -->|AI edit of an element| Element[ElementAiEditor]
    API -->|add, copy, remove, move| Ops[SlideOps]
    API --> Ops
    Writer --> Built
    Element -.->|new HTML to the client| API
    Ops --> Built
    Ops --> Plan[(Plan)]
```

## One chat turn

```mermaid
sequenceDiagram
    participant C as Client
    participant A as HTTP API
    participant R as ProjectRunner
    participant G as Agent
    C->>A: message
    A->>A: lock the project
    A->>R: start the turn
    R->>G: run the agent of the phase
    loop while the agent works
        G-->>R: text, tool calls, progress
        R-->>A: events
        A-->>C: events
    end
    R-->>A: Done
    A-->>C: Done
    A->>A: unlock the project
```

If the turn fails, the client gets an error event, and then `Done`.

## Phases

| Phase | Meaning | Agent of a chat turn | Next step |
|---|---|---|---|
| `draft` | New project. | Interview | The plan changes. |
| `interviewing` | The plan still misses something. | Interview | The plan is complete: `review`. |
| `review` | The plan is complete. | Interview | The user approves: `approved`. |
| `approved` | The user approved the plan. | Deck | The user asks for the deck. |
| `generating` | Writers add slides that the deck lacks. | Deck | The last writer ends: `generated` with a deck, else `approved`. |
| `generated` | The deck is ready. | Deck | The deck agent repairs or edits it. |

Nothing stores the phase. `Plan.phase(deck, writing=...)` derives it: `draft` before the first edit, then `interviewing` or `review` by what is missing, and `approved`, `generating` or `generated` after the approval. `WriterTasks.phase` gives it the deck and the running writers.

The user approves with a button of the client, not with a chat message. The API call is `POST …/plan/approve`.

After the approval, the deck agent has two plan tools, `add_plan_slides` and `set_motion`. It directs the writers: it can generate the deck, rewrite slides, add new slides, change the theme and read the state. In `generated`, the user can also add a blank slide, copy a slide, remove a slide, or move a slide. `SlideOps` does this without a model. It changes the plan and the deck, and the plan stays approved. Before the deck agent adds slides, it asks the user in the chat for what is missing and shows the new slides.

## Where to look

| Part | Job | Code in `decks/` |
|---|---|---|
| `ProjectRunner` | Runs one chat turn and streams its events. | `agents/runner.py` |
| Interview agent | Asks questions and edits the plan. | `agents/interview/` |
| Research agent | Researches a topic for the interview. | `agents/research/` |
| Deck agent | Directs the writers. Tools: `add_plan_slides`, `set_motion`, `set_theme`, `status`, and those of [orchestration](orchestration.md#tools). | `agents/deck/` |
| `SlideWriting`, `SlideReviewer` | Check, review and save the slide of a writer. | `agents/deck/services/` |
| Capabilities | Logs, tool failures, run failures, events, history trimming and budget. | `agents/capabilities.py` |
| Models | Builds the Claude and Azure models. | `agents/llm.py` |
| `DeckChecks` | Checks the slides of a deck and changes its theme. | `agents/deck/services/deck_checks.py` |
| `SlideOps` | Adds, copies, removes and moves slides. | `agents/deck/services/slide_ops.py` |
| `ElementAiEditor` | Changes one element with an instruction. | `agents/element/` |
| Picture description | Writes the `alt` of an upload. | `agents/upload/` |
| Slide package | Measures and renders slide HTML. | `slides/` |
| Stream events | The contract with the client. | `agents/models.py` |
| Repositories | Read and write the project data. | `repos/` |
| `Container` | Creates the clients, agents, and repositories. | `container.py` |

## Run context

`ProjectContext` in `agents/context.py` gives the tools of one chat turn their collaborators. `ProjectContext.create` makes a new one for each turn. A service that cannot be imported there is a `Protocol`, for example `LayoutChecks`.

## Tools of the agents

The interview agent and the deck agent put their tool tuple in a `FunctionToolset(sequential=True, strict=True)`. The writer is different: its own tool is `read_brief`, and its output is `save_slide`. The Harness also gives it `ask_parent`, to ask the deck agent a question. It has no `ToolFailures`, so a failed call of a writer does not use `failure_text`. An import-linter contract keeps `decks.models`, `decks.storages`, `decks.limits` and `decks.settings` free of Pydantic AI.

## Events of a turn

`ProjectRunner` starts each turn as a task. The client gets only the events in `agents/models.py`, joined in `StreamEvent`. `ClientEvents` in `agents/events.py` makes them from the events of Pydantic AI. A tool that must tell the client more calls `ctx.emit`.

The task never raises into the stream. It emits an `ErrorEvent`, stores the usage, and sends `Done`. When the client leaves, the runner cancels the turn and waits for it, with a time limit. The cancel of a turn stops a writer that the turn still waits for, but not a writer in the background ([orchestration](orchestration.md#stop-and-restart)).

A second turn on a project gets `TurnInProgressError`. See [the HTTP API](http-api.md) for the lock.

## Chat history

`ConversationRepository` in `repos/conversation.py` is the `ConversationStore` of the app. The id of the conversation is the id of the project. Each turn sets `conversation.usage` to zero, so that the limits and the meter count one turn.

## Tests

The smoke tests in `tests/smoke/` take one deck from chat to slides. `ScriptedModel` in `tests/smoke/scripted.py` answers for the model. The tests in `tests/live/` call the real Claude: run them with `-m live`.

## Project data

PostgreSQL holds the data of a project. The tables are in `repos/tables.py`, and the migrations are in `decks/migrations/`.

| Table | Content |
|---|---|
| `projects` | Owner, name, creation time and update time. |
| `plans` | The plan. |
| `decks` | The theme, the revision (a number that grows with each change), and the id and HTML of each slide. |
| `conversations`, `conversation_entries` | The chat, as the conversation store of Pydantic AI keeps it. A turn loads only the newest part. |
| `usages` | The tokens that the project used, and its budget. |
| `memories` | The standing directives. |

The file storage holds the files of each project under the prefix of its id: `assets/` (uploads of the user, `u<n>`) and `research.md` (the research of the topic).

`DECKS_STORAGE_BACKEND` selects the file storage: `local` (default), a folder on disk, or `s3`, one S3 bucket. The `Container` opens the S3 client and closes it. A missing bucket or an S3 server that does not answer gives `StorageUnavailableError` (503).

- Each project has one owner. See [login and ownership](http-api.md#login-and-ownership).
- Each write of a table or of `research.md` sets the update time of the project. The project list uses it for its order. An upload does not set it.
- Each repository operation is one transaction. No transaction stays open during a model call.
- A delete removes the files first, then the rows.

## Models and runs

`DECKS_AGENT_BACKEND` selects the model service: `claude` (default), with a Claude subscription, or `openai`, with Azure OpenAI. The `Container` builds the models and gives them to the agent factories. No other code knows the service.

A run that fails raises `ModelRunError` for a permanent failure and `ModelUnavailableError` for one that can pass. `RunErrors` converts the errors of Pydantic AI. A missing Claude CLI is permanent.

In a chat turn:

- A tool raises the errors of the app. `ToolFailures` gives their text to the model, which can then correct the call. The model gets only a generic text for another error.
- The tools of one answer run one after the other, so two edits of the plan do not lose one change.
- `ask_user_question` is an output tool of the interview agent, so it ends the turn.
- The conversation is stored at the end of the run, also when the run fails.
- A turn loads the newest `DECKS_HISTORY_LIMIT` entries, and `TrimOldOutputs` shortens the tool outputs of earlier turns in what the model gets.
- On Claude, a tool output is cut at 45,000 characters.
- The state of the deck is a state of the agent (`@agent.state`). The model gets it once, then only when it changed.

## Token budget

Each project has a budget of tokens. It counts the output, and the input that the model did not read from its cache. The default is `DECKS_TOKEN_BUDGET` (512,000), and the API can change it for one project. `ProjectUsage` in the `usages` table holds the budget and the tokens used. `cached_input` is a part of the input that the model read from its cache. It is shown, and it does not count against the budget.

| Work | Where the tokens are counted | When they are stored |
|---|---|---|
| A chat turn | `ProjectRunner`, from the usage of the conversation. | At the end of the turn, also when it failed or the client left. |
| A writer and its reviewer | `ProjectBudget` and `SlideWriting`. | After each model call. |
| An AI edit of an element | `DeckService`, with a `UsageMeter`. | At the end of the edit, also when it failed. |
| The description of an upload | `UploadService`, with a `UsageMeter`. | At the end of the upload. |

A project at its budget gets 409 `TokenBudgetExceededError` before a chat turn and before an AI edit. A writer also checks before each model call. A writer stores tokens while a turn can run, so `UsageRepository` has its own lock for each project. A turn that used tokens sends a `usage` event before `done`.

## Traces

`StepLogging` writes one `agent_step` log line for each model call and each tool call: the time, the error, the name of the agent or tool, and the tokens of a model call. The lines of one run have the same `trace_id`. No content is logged, and no trace leaves the process.

## Uploaded pictures

A user uploads a picture and mentions it in a message, for example `@u1`. The instructions of the interview agent and the deck agent list each upload: its id, path, size, and description. The agent cannot see the picture itself.

The interview agent can set the picture of a plan slide (`content.image`). The writer gets the list of the pictures of the project. A slide shows a picture as `<img src="assets/u1.png">`. `SlideBrief.picture_issues` reports an error when a slide must show a picture and does not.

The description of a picture comes from a model that read an untrusted file. Thus it is one short line, and the prompt says that it is data.

## Edit one element with AI

This is not a chat turn. It has no chat history and no phase. The client sends the `outer_html` of the selected element, an instruction, and the slide for context.

`ElementAiEditor` asks the model for the new element. It makes at most two tries. The result must be one HTML element. The server does not change the deck: it returns the new fragment, and the client puts it in the DOM and saves the slide.

| Guarantee | How |
|---|---|
| The agent cannot reach another element. | It gets only one element, and it has no tools. |
| A failed edit leaves no trace in the deck. | The server never writes the deck for it. |

## Rules that must stay true

| Rule | Reason |
|---|---|
| Only the start of the app creates the `Container`. | One owner closes the clients. |
| Choose the model only in the `Container`. A factory gets it as an argument. | A test can give every agent a scripted model. |
| Lock the project before you call `ProjectRunner`. The runner does not lock. Over HTTP, `lock_project` does it. | Two turns must not write at the same time. |
| A stream always ends with `Done`. An error is an event. | The client has one way to finish. |
| Change the deck only with `DeckRepository.commit`, under `DeckRepository.lock`. | Each change gets the next revision number, and a writer does not lose it. |
| `SlideOps` changes the plan and the deck together. If a step fails, it restores both. | The two must not disagree. |

## Read more

- [Deck generation](deck-generation.md)
- [Orchestration](orchestration.md)
- [Slide HTML](slide-html.md)
- [HTTP API](http-api.md)
- [AI rules](../rules/ai/README.md): agents, tools, context, sub-agents, streams, and sessions.
- [Template rules](../rules/python/templates.md): prompts.
