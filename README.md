# Deck Agents

[![pre-commit](https://github.com/phv2312/deck-agents/actions/workflows/pre-commit.yml/badge.svg)](https://github.com/phv2312/deck-agents/actions/workflows/pre-commit.yml)
[![pytest](https://github.com/phv2312/deck-agents/actions/workflows/pytest.yml/badge.svg)](https://github.com/phv2312/deck-agents/actions/workflows/pytest.yml)


![Demo: create a deck, approve the plan, watch the slides appear, and play an animated slide step by step](docs/images/demo.gif)

Deck Agents makes a slide deck from a chat. You tell it your idea, approve a plan, and watch
the slides appear. It is built with [Pydantic AI](https://ai.pydantic.dev) and its
[Harness](https://github.com/pydantic/pydantic-ai-harness). The browser app is in English.

## How it works

1. An interview agent asks questions and writes a plan. When the topic needs facts from the web,
   it first researches the topic and saves `research.md` in the project.
2. You approve the plan. No deck is built without your approval.
3. A deck agent starts one writer for each slide. The writers work in the background, so you can keep
   chatting, add a request to a slide that is in work, or stop the writers.
4. Each writer writes the HTML of one slide, with its own layout and diagrams. Headless Chrome checks
   the layout, and a reviewer agent looks at a picture of the slide.


## Quick start

You need Python 3.12 or later, [uv](https://docs.astral.sh/uv/), Node.js 20.19+, 22.13+ or 24+ with
npm, and Docker (for PostgreSQL).

```bash
git clone --recurse-submodules https://github.com/phv2312/deck-agents.git
cd deck-agents
uv sync
uv run playwright install --only-shell chromium   # the headless Chrome of the app
cp .env.example .env
```

`docs/rules/` is the submodule [agent-rules](https://github.com/phv2312/agent-rules). In a clone or a worktree where the folder is
empty, run `git submodule update --init`.

## Run the app

Start PostgreSQL and apply the migrations. Then start the API and the browser app in two terminals:

```bash
docker compose up -d --wait postgres
uv run python -m decks.migrations                    # after each change of the schema
uv run uvicorn decks.api.main:create_app --factory   # API on http://localhost:8000, Swagger at /docs
cd frontend && npm install && npm run dev            # app on http://localhost:5173
```

The dev server sends `/api` to the API. See [frontend/README.md](frontend/README.md) for the
frontend commands.

The app has no login on a local machine: `.env.example` sets `DECKS_ENVIRONMENT=local` and
`DECKS_AUTH_MODE=dev`. Add these two lines to an older `.env`, or the API does not start. Each user
sees only the projects that the user made. See
[login and ownership](docs/architecture/http-api.md#login-and-ownership).

Run one API worker: the locks and the slide writers are in the memory of one process. A restart stops
the writers that are in work. The saved slides stay.

PostgreSQL holds the project data (`DECKS_DATABASE_URL`, required). The uploaded pictures and the
research files are in `projects/`, or in S3 with `DECKS_STORAGE_BACKEND=s3` (see
[.env.example](.env.example)). The app does not copy files from one backend to the other. A project
that an older version saved in `projects/` does not show.

For AWS S3, the role of the app needs `s3:ListBucket` on the bucket, and `s3:GetObject`,
`s3:PutObject` and `s3:DeleteObject` on its objects. Without `s3:ListBucket`, AWS answers 403, not
404, for a file that does not exist, and the app then answers 503.

## Run in Docker

The local stack has the API with Chromium, PostgreSQL and SeaweedFS (an S3 API). The `migrate`
service applies the migrations before the app starts. The app stores the pictures and the research
files in the SeaweedFS bucket `decks`, under one prefix for each project.

```bash
docker compose up -d --build --wait   # API on http://localhost:8000
docker compose down                   # add -v to delete the data
```

The `app` service reads `.env`. In a container there is no login of the Claude CLI, so set
`CLAUDE_CODE_OAUTH_TOKEN`. Each port is open on `127.0.0.1` only.

| Service | Address | Local login |
|---|---|---|
| `app` | `127.0.0.1:8000` | none (dev mode) |
| `postgres` | `127.0.0.1:5432`, database `decks` | `decks` / `decks-local` |
| `seaweedfs` | `http://127.0.0.1:8333`, bucket `decks` | `decks` / `decks-local-secret` |

Headless Chrome runs with its sandbox. For this, the `app` service uses `docker/seccomp-chromium.json`: the
default seccomp profile of Docker, plus one rule for `clone` and `unshare`. A host that runs the
image without Compose needs the same option. It also needs a stop timeout of 40 seconds (Docker waits
10): a chat turn that a stop cancels then stores its text and its tokens.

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

   `uv run pytest` runs the smoke tests. `uv run pytest -m live` calls the real Claude. The tests
   need Docker: they start their own PostgreSQL. With Colima, set
   `TESTCONTAINERS_DOCKER_SOCKET_OVERRIDE=/var/run/docker.sock`.

   When you change `frontend/`, run these checks too:

   ```bash
   cd frontend
   npm run typecheck
   npm run lint
   npm run build
   ```

5. Commit with a Conventional Commits subject, without tool attribution. See
   [docs/rules/common/git-commit.md](https://github.com/phv2312/agent-rules/blob/main/common/git-commit.md).
