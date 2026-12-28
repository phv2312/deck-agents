# Tests

This project keeps few tests. A person does not read generated unit tests, and writing and repairing them costs tokens.

This rule overrides each rule in `docs/rules/` that asks for a test.

## Rules

- Do not write a new test unless the user asks for it.
- When a test fails after a change, fix the code, or update the test if the behaviour changed on purpose.
- Do not add a test to show that a change works. Run the checks, and use the app.

## The two layers

| Folder | What it covers | When it runs |
|---|---|---|
| `tests/smoke/` | The app starts, and the main flow runs from end to end with fakes for the paid services. | `uv run pytest`, after each change and in CI. |
| `tests/live/` | The main flow with the real services. | `uv run pytest -m live`, only when the user asks. It costs money or quota. |

A smoke test never calls a paid service, for example a real model.
