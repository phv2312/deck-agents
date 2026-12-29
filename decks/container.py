import asyncio
import tempfile
from collections import defaultdict
from collections.abc import Callable
from contextlib import AsyncExitStack
from functools import cached_property
from pathlib import Path
from typing import Self, assert_never

import httpx
from aiobotocore.config import AioConfig
from aiobotocore.session import get_session
from openai import AsyncAzureOpenAI
from pydantic_ai import Agent
from pydantic_ai.models import Model
from pydantic_ai.native_tools import WebSearchTool
from pydantic_ai.workspaces import LocalWorkspaceBackend, Workspace
from pydantic_ai_harness.sub_agents import DelegationTasks

from decks import limits
from decks.agents.context import ProjectContext
from decks.agents.deck.factories import (
    build_deck_agent,
    build_slide_reviewer_agent,
    build_writer_agent,
)
from decks.agents.deck.prompts import DeckPrompts
from decks.agents.deck.services.reviewer import SlideReviewer
from decks.agents.deck.services.writer_tasks import WriterTasks
from decks.agents.deck.services.writing import SlideWriting
from decks.agents.element.factories import build_element_agent
from decks.agents.element.services import ElementAiEditor
from decks.agents.interview.factories import build_interview_agent
from decks.agents.llm import AgentModels
from decks.agents.models import Question
from decks.agents.research.factories import build_research_agent
from decks.agents.research.tools import ResearchTool
from decks.agents.runner import ProjectRunner
from decks.agents.upload.factories import build_describe_agent
from decks.agents.upload.services import ImageDescriber
from decks.auth.authenticators import AlbAuthenticator, Authenticator, DevAuthenticator
from decks.auth.origins import OriginPolicy
from decks.db.database import Database
from decks.exceptions import ContainerNotOpenError
from decks.repos import ProjectRepositories
from decks.settings import AgentBackend, AuthMode, AzureOpenAISettings, Settings
from decks.slides.chrome import Chrome
from decks.slides.measure import LayoutMeasurer
from decks.slides.pages import DeckPages
from decks.slides.render import SlideRenderer
from decks.storages.interface import FileStorage
from decks.storages.local import LocalStorage
from decks.storages.models import StorageBackend
from decks.storages.s3 import S3Storage


class Container:
    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._stack = AsyncExitStack()
        self._storages: Callable[[str], FileStorage] | None = None

    async def __aenter__(self) -> Self:
        # First on the stack, so it closes after the writers that use it.
        self._stack.push_async_callback(self.database.dispose)
        self._storages = await self._open_storages()
        await self._stack.enter_async_context(self.tasks.opened())
        return self

    async def __aexit__(self, *exc: object) -> None:
        await self.close()

    async def close(self) -> None:
        await self._stack.aclose()

    @property
    def azure(self) -> AzureOpenAISettings:
        assert self._settings.azure is not None  # Settings reads it for the openai backend
        return self._settings.azure

    @cached_property
    def azure_client(self) -> AsyncAzureOpenAI:
        azure = self.azure
        client = AsyncAzureOpenAI(
            azure_endpoint=azure.endpoint,
            api_key=azure.api_key.get_secret_value(),
            api_version=azure.api_version,
        )
        self._stack.push_async_callback(client.close)
        return client

    @cached_property
    def model(self) -> Model:
        """The model of every agent but the reviewer."""
        return self._model(None)

    @cached_property
    def reviewer_model(self) -> Model:
        match self._settings.agent_backend:
            case AgentBackend.OPENAI:
                name = self.azure.reviewer_deployment
            case AgentBackend.CLAUDE:
                name = self._settings.claude.reviewer_model
            case _:
                assert_never(self._settings.agent_backend)
        return self.model if name is None else self._model(name)

    def _model(self, name: str | None) -> Model:
        """The model ``name`` of the chosen backend, or its normal model."""
        match self._settings.agent_backend:
            case AgentBackend.OPENAI:
                return AgentModels().azure(
                    self.azure_client, self.azure, name or self.azure.deployment
                )
            case AgentBackend.CLAUDE:
                claude = self._settings.claude
                return AgentModels().claude(name or claude.model, claude)
            case _:
                assert_never(self._settings.agent_backend)

    @cached_property
    def prompts(self) -> DeckPrompts:
        return DeckPrompts()

    @cached_property
    def chrome(self) -> Chrome:
        folder = tempfile.TemporaryDirectory(prefix="decks-chrome-")
        self._stack.callback(folder.cleanup)
        return Chrome(Workspace(LocalWorkspaceBackend(Path(folder.name))))

    @cached_property
    def pages(self) -> DeckPages:
        return DeckPages()

    @cached_property
    def checker(self) -> LayoutMeasurer:
        return LayoutMeasurer(self.chrome, self.pages)

    @cached_property
    def reviewer(self) -> SlideReviewer:
        return SlideReviewer(
            build_slide_reviewer_agent(self.reviewer_model),
            SlideRenderer(self.chrome, self.pages),
            self.prompts,
        )

    @cached_property
    def writer_agent(self) -> Agent[ProjectContext, str]:
        settings = self._settings
        reviewer = self.reviewer if settings.reviewer_enabled else None
        return build_writer_agent(
            self.model,
            SlideWriting(reviewer, self.prompts),
            attempts=settings.writer_max_attempts,
            concurrency=settings.writer_concurrency,
        )

    @cached_property
    def interview_agent(self) -> Agent[ProjectContext, str | Question]:
        return build_interview_agent(self.model, self.research)

    @cached_property
    def research(self) -> ResearchTool | None:
        """``None`` for a model without web search, such as Azure with chat completions."""
        if WebSearchTool not in self.model.profile.get("supported_native_tools", frozenset()):
            return None
        return ResearchTool(build_research_agent(self.model))

    @cached_property
    def deck_agent(self) -> Agent[ProjectContext, str]:
        return build_deck_agent(self.model, self.writer_agent)

    @cached_property
    def element_ai(self) -> ElementAiEditor:
        return ElementAiEditor(build_element_agent(self.model))

    @cached_property
    def image_describer(self) -> ImageDescriber:
        return ImageDescriber(build_describe_agent(self.model))

    @property
    def settings(self) -> Settings:
        return self._settings

    @cached_property
    def authenticator(self) -> Authenticator:
        auth = self._settings.auth
        match auth.mode:
            case AuthMode.DEV:
                return DevAuthenticator(auth.dev_user)
            case AuthMode.ALB:
                # Settings.check_auth requires them for this mode.
                assert auth.alb_arn is not None
                assert auth.issuer is not None
                assert auth.client_id is not None
                http = httpx.AsyncClient(timeout=limits.AUTH_KEY_SECONDS.value)
                self._stack.push_async_callback(http.aclose)
                return AlbAuthenticator(
                    http, alb_arn=auth.alb_arn, issuer=auth.issuer, client_id=auth.client_id
                )
            case _:
                assert_never(auth.mode)

    @cached_property
    def origin_policy(self) -> OriginPolicy:
        auth = self._settings.auth
        match auth.mode:
            case AuthMode.DEV:
                return OriginPolicy(frozenset(self._settings.cors_origins), local=True)
            case AuthMode.ALB:
                assert auth.public_origin is not None  # Settings.check_auth requires it
                return OriginPolicy(frozenset({auth.public_origin.rstrip("/")}))
            case _:
                assert_never(auth.mode)

    @cached_property
    def database(self) -> Database:
        return Database(self._settings.database.url.get_secret_value())

    async def _open_storages(self) -> Callable[[str], FileStorage]:
        """Open the chosen backend. Return the factory of the storage under one folder or prefix."""
        match self._settings.storage_backend:
            case StorageBackend.LOCAL:
                root = self._settings.projects_root
                return lambda folder: LocalStorage(root / folder)
            case StorageBackend.S3:
                s3 = self._settings.s3
                assert s3 is not None  # Settings reads it for the s3 backend
                secret = s3.secret_access_key
                client = await self._stack.enter_async_context(
                    get_session().create_client(
                        "s3",
                        region_name=s3.region,
                        endpoint_url=s3.endpoint_url,
                        aws_access_key_id=s3.access_key_id,
                        aws_secret_access_key=None if secret is None else secret.get_secret_value(),
                        config=AioConfig(
                            connect_timeout=limits.STORAGE_CONNECT_SECONDS.value,
                            read_timeout=limits.STORAGE_READ_SECONDS.value,
                            retries={
                                "total_max_attempts": limits.STORAGE_ATTEMPTS.value,
                                "mode": "standard",
                            },
                            # A server with its own endpoint has no DNS name for each bucket.
                            s3={"addressing_style": "path" if s3.endpoint_url else "auto"},
                        ),
                    )
                )
                return lambda folder: S3Storage(
                    client, bucket=s3.bucket, prefix=f"{s3.prefix.strip('/')}/{folder}"
                )
            case _:
                assert_never(self._settings.storage_backend)

    @cached_property
    def repositories(self) -> ProjectRepositories:
        if self._storages is None:
            raise ContainerNotOpenError
        return ProjectRepositories(
            self.database,
            self._storages(""),
            self._storages,
            token_budget=self._settings.token_budget,
        )

    @cached_property
    def project_locks(self) -> defaultdict[str, asyncio.Lock]:
        """One write lock for each project, in the memory of this process: run one worker."""
        return defaultdict(asyncio.Lock)

    @cached_property
    def tasks(self) -> DelegationTasks:
        """The writers that run or ran, in the memory of this process: run one worker."""
        return DelegationTasks()

    @cached_property
    def writer_tasks(self) -> WriterTasks:
        return WriterTasks(self.tasks)

    @cached_property
    def runner(self) -> ProjectRunner:
        runner = ProjectRunner(
            self.interview_agent,
            self.deck_agent,
            tasks=self.tasks,
            history_limit=self._settings.history_limit,
            max_turns=self._settings.max_turns,
        )
        # Above the database on the stack, so the last turns can still store their result.
        self._stack.push_async_callback(runner.close)
        return runner
