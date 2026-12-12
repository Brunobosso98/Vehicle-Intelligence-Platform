import os
from collections.abc import AsyncIterator, Callable
from contextlib import asynccontextmanager
from typing import cast

from fastapi import FastAPI
from sqlalchemy.pool import NullPool
from starlette.responses import Response
from starlette.types import ASGIApp

from vehicle_platform.acquisition.capabilities import AcquisitionCapabilitySource
from vehicle_platform.acquisition.service import AcquisitionPublisher
from vehicle_platform.agents.config import AgentSettings
from vehicle_platform.agents.investigation.repository import InvestigationRepository
from vehicle_platform.agents.investigation.routes import investigation_router
from vehicle_platform.agents.investigation.service import InvestigationService
from vehicle_platform.agents.provider import AgentError, Provider
from vehicle_platform.agents.repository import AgentRepository
from vehicle_platform.agents.routes import agent_router
from vehicle_platform.agents.service import AgentService
from vehicle_platform.api.budgets import AgentRequestBudgetMiddleware, ResourceBudgetMiddleware
from vehicle_platform.api.contracts import ErrorResponse
from vehicle_platform.api.errors import register_errors
from vehicle_platform.api.middleware import CorrelationMiddleware
from vehicle_platform.api.routes import router
from vehicle_platform.core.config import Settings
from vehicle_platform.infrastructure.database import Database, DatabaseProbe
from vehicle_platform.knowledge.embeddings import EmbeddingSettings
from vehicle_platform.knowledge.queries import QueryEmbeddingEncoder
from vehicle_platform.knowledge.repository import KnowledgeRepository
from vehicle_platform.knowledge.retrieval import KnowledgeService
from vehicle_platform.knowledge.routes import knowledge_router
from vehicle_platform.observability.telemetry import Telemetry
from vehicle_platform.prediction_evidence.service import PredictionEvidenceService
from vehicle_platform.predictions.budgets import (
    PredictionBudgetState,
    PredictionRequestBudgetMiddleware,
)
from vehicle_platform.predictions.routes import prediction_router
from vehicle_platform.predictions.service import PredictionService


class PlatformAPI(FastAPI):
    def build_middleware_stack(self) -> ASGIApp:
        return CorrelationMiddleware(super().build_middleware_stack(), self.state.telemetry)


def create_app(
    settings: Settings | None = None,
    probe: DatabaseProbe | None = None,
    telemetry: Telemetry | None = None,
) -> FastAPI:
    # BaseSettings resolves DATABASE_URL from the environment at runtime.
    config_factory = cast(Callable[[], Settings], Settings)
    config = settings if settings is not None else config_factory()
    database = Database(config) if probe is None else None
    dependency = probe if probe is not None else database
    if dependency is None:
        raise RuntimeError("Database dependency not initialized")
    signals = telemetry or Telemetry(config, database)
    publisher = AcquisitionPublisher(config)
    agent_config = AgentSettings(
        environment=config.environment,
        prediction_service_enabled=config.prediction_service_enabled,
    )
    agent_database = Database(config, command_timeout=3, pool_pre_ping=False, poolclass=NullPool)
    prediction_database = (
        Database(
            config,
            command_timeout=config.prediction_request_timeout_seconds,
            pool_pre_ping=False,
            poolclass=NullPool,
        )
        if config.prediction_service_enabled
        else None
    )
    if config.environment == "production" and agent_config.provider == "deterministic":
        raise ValueError("Deterministic agent provider is restricted to development/test")

    wait_provider_used = False
    timeout_provider_used = False

    def provider_factory() -> Provider:
        nonlocal timeout_provider_used, wait_provider_used
        test_provider_fault = os.environ.get("VIP_AGENT_TEST_PROVIDER_FAULT")
        if config.environment == "test" and test_provider_fault == "wait_after_tool":
            if wait_provider_used:
                from vehicle_platform.agents.scripted_provider import DeterministicProvider

                return DeterministicProvider()
            from vehicle_platform.agents.scripted_provider import WaitAfterToolProvider

            wait_provider_used = True
            return WaitAfterToolProvider()
        if config.environment == "test" and test_provider_fault in {
            "provider_retry_once",
            "provider_retry_rate_limit_and_unavailable",
            "provider_retry_mutated_error",
        }:
            from vehicle_platform.agents.scripted_provider import RetryOnceProvider

            error_categories: tuple[str, ...]
            if test_provider_fault == "provider_retry_rate_limit_and_unavailable":
                error_categories = ("provider_rate_limit", "provider_unavailable")
            elif test_provider_fault == "provider_retry_mutated_error":
                mutated_error = os.environ.get("VIP_AGENT_TEST_RETRY_ERROR_CATEGORY")
                if mutated_error not in {"provider_rate_limit", "provider_unavailable"}:
                    raise ValueError("Invalid mutated retry error category")
                error_categories = ("provider_unavailable", mutated_error)
            else:
                error_categories = ("provider_unavailable",)
            return RetryOnceProvider(error_categories)
        if config.environment == "test" and test_provider_fault == "provider_timeout_once":
            if timeout_provider_used:
                from vehicle_platform.agents.scripted_provider import DeterministicProvider

                return DeterministicProvider()
            from vehicle_platform.agents.scripted_provider import ProviderTimeoutProbe

            timeout_provider_used = True
            return ProviderTimeoutProbe()
        if config.environment == "test" and test_provider_fault == "repeated_tool_loop":
            from vehicle_platform.agents.scripted_provider import RepeatedToolRequestProvider

            return RepeatedToolRequestProvider()
        if config.environment == "test" and test_provider_fault == "wrong_tool_schema":
            from vehicle_platform.agents.scripted_provider import WrongToolSchemaProvider

            return WrongToolSchemaProvider()
        if config.environment == "test" and test_provider_fault == "specialist_timeout":
            from vehicle_platform.agents.scripted_provider import SpecialistTimeoutProbe

            return SpecialistTimeoutProbe()
        if config.environment == "test" and test_provider_fault == "provider_canary":
            from vehicle_platform.agents.scripted_provider import ProviderCanaryBoundaryProbe

            canary = os.environ.get("VIP_AGENT_TEST_SECRET_CANARY")
            if not canary:
                raise ValueError("provider boundary fixture requires a secret canary")
            return ProviderCanaryBoundaryProbe(canary)
        if config.environment == "test" and test_provider_fault == "forged_citation":
            from vehicle_platform.agents.scripted_provider import ForgedCitationProvider

            return ForgedCitationProvider()
        if config.environment == "test" and test_provider_fault == "conflicting_unit":
            from vehicle_platform.agents.scripted_provider import ConflictingUnitProvider

            return ConflictingUnitProvider()
        if config.environment == "test" and test_provider_fault == "malformed_json":
            from vehicle_platform.agents.scripted_provider import ScriptedProvider

            return ScriptedProvider([AgentError("provider_invalid_response")])
        if agent_config.provider == "deterministic":
            from vehicle_platform.agents.scripted_provider import DeterministicProvider

            return DeterministicProvider()
        from vehicle_platform.agents.openai_provider import OpenAIProvider

        return OpenAIProvider(agent_config)

    agent_service = AgentService(
        AgentRepository(agent_database), agent_config, signals, provider_factory
    )
    knowledge_repository = KnowledgeRepository(database or agent_database, signals)
    embedding_config = EmbeddingSettings(_env_file=".env")

    def redact_knowledge(value: str) -> str:
        value = agent_service.redact(value)
        key = embedding_config.agent_api_key
        return (
            value.replace(key.get_secret_value(), "[redacted]")
            if key and key.get_secret_value()
            else value
        )

    query_encoder = QueryEmbeddingEncoder(
        knowledge_repository,
        embedding_config,
        signals,
        confirmed=os.environ.get("VIP_8_CONFIRM_EMBEDDING_SPEND") == "yes",
        allow_paid=config.environment != "test",
    )
    knowledge_service = KnowledgeService(
        knowledge_repository, signals, query_encoder, redact_knowledge
    )
    agent_service.knowledge = knowledge_service
    investigation_service = InvestigationService(
        agent_service,
        InvestigationRepository(agent_service.repository, signals),
        AcquisitionCapabilitySource(database or agent_database),
    )
    # The disabled service is unreachable behind admission middleware; retaining its router
    # keeps the OpenAPI contract stable without opening a second database pool.
    prediction_service = PredictionService(
        config,
        prediction_database if prediction_database is not None else cast(Database, dependency),
        telemetry=signals,
    )
    prediction_evidence_service = PredictionEvidenceService(
        prediction_database if prediction_database is not None else cast(Database, dependency),
        model_artifacts=prediction_service.model_artifacts,
        anomaly_artifacts=prediction_service.anomaly_artifacts,
        telemetry=signals,
        timeout_seconds=min(config.prediction_request_timeout_seconds, 6.0),
    )
    prediction_budget_state = PredictionBudgetState()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        try:
            yield
        finally:
            await investigation_service.close()
            await agent_service.close()
            await query_encoder.close()
            await publisher.close()
            await prediction_service.close()
            if prediction_database is not None:
                await prediction_database.close()
            if database is not None:
                await database.close()
            await agent_database.close()
            signals.shutdown()

    app = PlatformAPI(
        title="Vehicle Intelligence Platform",
        version=config.app_version,
        lifespan=lifespan,
        responses={status: {"model": ErrorResponse} for status in (422, 429, 500, 503)},
    )
    app.state.telemetry = signals
    app.state.acquisition_publisher = publisher
    app.state.prediction_service = prediction_service
    app.state.prediction_evidence_service = prediction_evidence_service
    app.state.prediction_budget_state = prediction_budget_state
    app.add_middleware(ResourceBudgetMiddleware)
    app.add_middleware(AgentRequestBudgetMiddleware)
    app.add_middleware(
        PredictionRequestBudgetMiddleware,
        settings=config,
        telemetry=signals,
        state=prediction_budget_state,
    )
    app.include_router(router(config, dependency, signals))
    app.include_router(prediction_router(prediction_service, prediction_evidence_service))
    app.state.knowledge_service = knowledge_service
    app.include_router(knowledge_router(knowledge_service, agent_service))
    app.state.agent_service = agent_service
    app.state.investigation_service = investigation_service
    app.include_router(agent_router(agent_service))
    app.include_router(investigation_router(investigation_service))
    register_errors(app, signals)

    @app.get("/metrics", include_in_schema=False)
    async def metrics() -> Response:
        return Response(signals.render_metrics(), media_type="text/plain; version=0.0.4")

    return app
