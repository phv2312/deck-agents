# Project Layout

This file tells where each file goes. Organize the code by feature, not by type. A change to one feature then stays in one folder.

An area rule can add a package or give a different layout, for example for agents or background work. Then its layout wins.

## Layout

`<app>` is the top-level package.

```
<app>/
  settings.py        # Settings
  container.py       # Container: creates and connects the process-wide objects
  exceptions.py      # AppError, the base class of all errors
  <feature>/
    models.py        # data classes and pydantic models
    services.py      # business logic
    repositories.py  # stores and repositories
    <strategies>.py  # a strategy base class and its strategies
    commands.py      # CLI commands
    exceptions.py    # feature errors
    templates/       # Jinja2 templates
tests/               # see testing.md
scripts/             # commands that a developer runs by hand
docs/                # documents
```

Add a file only when the feature needs it. The folders of tests are in [testing.md](../common/testing.md).

## Where a new file goes

Take the first row that fits.

| The code | Put it in |
|---|---|
| Has a place in an area rule. | That place. |
| Belongs to one feature. | `<app>/<feature>/` |
| Is a client of an outside system that one feature uses. | `<app>/<feature>/<system>_client.py` |
| Is a command of the product. | `<app>/<feature>/commands.py` |
| Is a command that only a developer runs. | `scripts/` |
| Is a setting. | `<app>/settings.py` |
| Creates or connects objects. | `<app>/container.py` |
| Is a model or a repository that two or more features use. | A shared package. See [shared models and repositories](#shared-models-and-repositories). |
| Is a function or a `Protocol` that two or more features use. | The feature that owns its noun. See [shared functions](#shared-functions). |
| Talks to one kind of outside system for many features, for example file storage. | A package with the name of that job, for example `<app>/storages/`. |
| Is a fixture or a fake for tests. | `tests/conftest.py`, or a module with the name of what it replaces, for example `tests/fake_mailer.py`. |

## Shared functions

The feature that owns the noun of the function keeps it, and the other features import it. The import must not make a cycle. See [modular-design.md](./modular-design.md#dependency-cycles).

When no feature owns the noun, make a module at the top of `<app>/` with the name of the subject, for example `<app>/money.py`.

## Names

A name tells what the code does. Do not use `utils`, `helpers`, `misc`, `common`, `core`, `shared`, or `lib`. Each of them accepts any code, so it grows without limit.

```
# Wrong: the reader cannot know where the code for money is.
<app>/
  utils/
    helpers.py
    common.py

# Correct
<app>/
  money.py
  orders/
    order_numbers.py
```

## Features

A feature is one thing of the domain, for example orders or tickets. It is not a kind of code.

```
# Wrong: one change to orders touches three folders.
<app>/
  models/
    order.py
    ticket.py
  services/
    order.py
    ticket.py
  repositories/
    order.py
    ticket.py

# Correct
<app>/
  orders/
    models.py
    services.py
    repositories.py
  tickets/
    models.py
    services.py
    repositories.py
```

A feature can have a feature inside it, when the inner one has no user outside the outer one.

```
<app>/
  orders/
    services.py
    refunds/         # only orders use refunds
      services.py
```

## Shared models and repositories

The owner of a noun is the feature that creates or changes its data. When there is one owner, the code stays in it, and the other features import it. A shared package is correct when the noun has no single owner. All these conditions must be true:

- Two or more features use the code.
- No feature creates or changes the data, or two or more features do.
- The shared package has only data and storage. Methods of a model stay on the model, as [oop.md](./oop.md) tells. Business logic stays in a feature.
- The shared package never imports a feature.
- Each module has the name of one noun. No `models.py` collects all of them.

| Shared code | Put it in |
|---|---|
| Models | `<app>/models/<noun>.py` |
| Tables | `<app>/tables/<noun>.py` |
| Repositories | `<app>/repositories/<noun>.py` |
| Errors of a shared repository | `<app>/repositories/exceptions.py` |

```
# Wrong: only tickets use this model, and one file collects all models.
<app>/
  models/
    models.py        # Customer, Ticket, TicketReply
  tickets/
    services.py

# Correct
<app>/
  models/
    customer.py      # orders and billing both change it
  repositories/
    customer.py
  tickets/
    models.py        # Ticket, TicketReply
    services.py
```

Enforce the direction with import-linter. [tooling.md](./tooling.md#shared-packages) has the contract.

## When to split a file

Split a file at the size limit of [modular-design.md](./modular-design.md#file-size), or when it has two subjects. Make a package with the name of the file. Name each module by its subject, not by a number or by `part`.

```
# Wrong
orders/
  services.py
  services_2.py
  services_utils.py

# Correct
orders/
  services/
    checkout.py
    refunds.py
```

Move each caller to the new path in the same change. Do not keep a module that only exports the old names.

## The root of the repository

The root has the project files, `<app>/`, `tests/`, `scripts/`, `docs/`, and one folder for each other app that you deploy, for example `frontend/`. Do not put notes, experiments, or generated output there. Keep generated output out of Git.

## Checks

This command must print nothing. Replace `<app>` with the name of the package, and remove a folder that you do not have. When one of these words is a noun of your domain, remove it from the command.

```bash
find <app> tests scripts -not -path '*/__pycache__*' \
  | grep -E '/([a-z0-9_]*_)?(utils?|helpers?|misc|common|core|shared|lib)(\.py)?$'
```

## Checklist

- [ ] Is each new file in the folder of its feature?
- [ ] Does each shared model or repository have two or more users and no single owner?
- [ ] Is each folder and file named for what it does?
- [ ] Is the root free of notes, experiments, and output?
