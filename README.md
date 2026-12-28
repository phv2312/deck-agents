# Deck Agents

[![pre-commit](https://github.com/phv2312/deck-agents/actions/workflows/pre-commit.yml/badge.svg)](https://github.com/phv2312/deck-agents/actions/workflows/pre-commit.yml)
[![pytest](https://github.com/phv2312/deck-agents/actions/workflows/pytest.yml/badge.svg)](https://github.com/phv2312/deck-agents/actions/workflows/pytest.yml)


![Demo: create a deck, answer the interview, approve the plan, and watch the slides appear](docs/images/demo.gif)

Deck Agents makes a slide deck from a chat. You tell it your idea, approve a plan, and watch
the slides appear. It is built with [Pydantic AI](https://ai.pydantic.dev) and its
[Harness](https://github.com/pydantic/pydantic-ai-harness). The browser app is in Vietnamese.

## How it works

1. An interview agent asks questions and writes a plan.
2. You approve the plan. No deck is built without your approval.
3. A deck agent starts one writer for each slide. The writers work in the background, so you can keep
   chatting, add a request to a slide that is in work, or stop the writers.
4. Each writer writes the HTML of one slide, with its own layout and diagrams. Headless Chrome checks
   the layout, and a reviewer agent looks at a picture of the slide.

A slide about a process can be animated: you play it step by step in the editor.

You can then edit the deck in the browser: change a slide by hand or with an instruction in plain
words, and add, copy, move or remove slides. You can also upload pictures, set rules for all slides,
and give each project a token budget. The app has no export to PPTX or PDF.

## Quick start

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), Node.js 20.19+, 22.13+ or 24+ with
npm, and Chrome or Chromium.

```bash
git clone --recurse-submodules https://github.com/phv2312/deck-agents.git
cd deck-agents
uv sync
cp .env.example .env
```

`docs/rules/` is the submodule [agent-rules](https://github.com/phv2312/agent-rules). In a clone or a worktree where the folder is
empty, run `git submodule update --init`.

In `.env`, choose what runs the agents:

- **Claude (default).** Install [Claude Code](https://docs.claude.com/en/docs/claude-code/overview),
  run `claude setup-token`, and set `CLAUDE_CODE_OAUTH_TOKEN` to the token. To use the login of the
  Claude CLI on this machine instead, remove the line. Do not leave the placeholder `<your-token>`:
  the app sends it as a real token. The runs count against your subscription.
- **Azure OpenAI.** Set `DECKS_AGENT_BACKEND=openai` and the `AZURE_OPENAI_*` values.

When the app cannot find Chrome, set `CHROME_PATH` in your shell. The app does not read it from `.env`.

## Run the app

Start the API and the browser app in two terminals:

```bash
uv run uvicorn decks.api.main:create_app --factory   # API on http://localhost:8000, Swagger at /docs
cd frontend && npm install && npm run dev            # app on http://localhost:5173
```

The dev server sends `/api` to the API. See [frontend/README.md](frontend/README.md) for the
frontend commands.

Run one API worker: the locks and the slide writers are in the memory of one process. A restart stops
the writers that are in work. The saved slides stay. The decks are stored in `projects/`.

## List the limits

```bash
uv run python -m decks.audit   # each limit and its reason
```

## Documentation

| Document | Content |
|---|---|
| [docs/architecture/](docs/architecture/README.md) | How the system is built. |
| [docs/scenarios/](docs/scenarios/README.md) | How to use the app, in steps. Also a light smoke test. |
| [docs/rules/](https://github.com/phv2312/agent-rules) | Coding, testing, documentation, and commit rules. |
| [CLAUDE.md](CLAUDE.md) | Entry point for humans and AI agents. |

## Contributing

1. Read [CLAUDE.md](CLAUDE.md) and the rule file for your task in [docs/rules/](https://github.com/phv2312/agent-rules).
2. Make your change. Do not add a test unless it is asked for: see
   [docs/rules/common/testing.md](https://github.com/phv2312/agent-rules/blob/main/common/testing.md).
3. Update the matching document in `docs/`.
4. Run all checks. All of them must pass. On every push and pull request to `main`, GitHub Actions
   runs `pre-commit` (ruff and ty) and `pytest`. It does not run `lint-imports` or the frontend checks,
   so run them yourself:

   ```bash
   uv run ruff check
   uv run ruff format --check
   uv run ty check
   uv run lint-imports
   uv run pytest
   ```

   `uv run pytest` runs the smoke tests. `uv run pytest -m live` calls the real Claude.

   When you change `frontend/`, run these checks too:

   ```bash
   cd frontend
   npm run typecheck
   npm run lint
   npm run build
   ```

5. Commit with a Conventional Commits subject, without tool attribution. See
   [docs/rules/common/git-commit.md](https://github.com/phv2312/agent-rules/blob/main/common/git-commit.md).
