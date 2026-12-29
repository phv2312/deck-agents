from collections.abc import AsyncGenerator
from typing import Annotated

import structlog
from fastapi import Depends, Request, Security
from fastapi.security import APIKeyCookie, APIKeyHeader

from decks.agents.exceptions import TurnInProgressError
from decks.api.exceptions import ContainerNotStartedError
from decks.api.payloads import ProjectId
from decks.auth.exceptions import CrossSiteRequestError
from decks.auth.models import Credentials, User
from decks.container import Container
from decks.repos import ProjectRepositories

ALB_TOKEN = APIKeyHeader(name="x-amzn-oidc-data", scheme_name="AlbToken", auto_error=False)
DEV_USER_HEADER = APIKeyHeader(name="X-Dev-User", scheme_name="DevUserHeader", auto_error=False)
# A browser sends no custom header for an image or a frame, but it sends the cookie.
DEV_USER_COOKIE = APIKeyCookie(name="decks_dev_user", scheme_name="DevUserCookie", auto_error=False)


async def get_container(request: Request) -> Container:
    try:
        return request.app.state.container
    except AttributeError as error:
        raise ContainerNotStartedError from error


ContainerDep = Annotated[Container, Depends(get_container)]


async def get_current_user(
    container: ContainerDep,
    alb_token: Annotated[str | None, Security(ALB_TOKEN)],
    dev_header: Annotated[str | None, Security(DEV_USER_HEADER)],
    dev_cookie: Annotated[str | None, Security(DEV_USER_COOKIE)],
) -> User:
    credentials = Credentials(alb_token=alb_token, dev_user=dev_header or dev_cookie)
    user = await container.authenticator.authenticate(credentials)
    structlog.contextvars.bind_contextvars(user_id=user.id)
    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]


async def require_allowed_origin(request: Request, container: ContainerDep) -> None:
    if not container.origin_policy.allows(request.method, request.headers.get("origin")):
        raise CrossSiteRequestError


async def get_repositories(container: ContainerDep, user: CurrentUserDep) -> ProjectRepositories:
    return container.repositories.owned_by(user.id)


RepositoriesDep = Annotated[ProjectRepositories, Depends(get_repositories)]


async def require_project_owner(request: Request, repositories: RepositoriesDep) -> None:
    """Answer 404 for a project of another user, on each route that has a ``project_id``.

    It runs before the dependencies of a route, so before the project lock.
    """
    project_id = request.path_params.get("project_id")
    if project_id is not None:
        await repositories.for_project(project_id)


async def lock_project(project_id: ProjectId, container: ContainerDep) -> AsyncGenerator[None]:
    lock = container.project_locks[project_id]
    if lock.locked():
        raise TurnInProgressError(project_id)
    async with lock:
        yield


ProjectLock = Depends(lock_project)
