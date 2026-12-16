import json
import re
from collections.abc import AsyncIterator, Iterable
from contextlib import asynccontextmanager
from typing import Any
from uuid import UUID, uuid4

from mcp.server.auth.settings import AuthSettings
from mcp.server.lowlevel.helper_types import ReadResourceContents
from mcp.server.mcpserver import Context, MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ResourceNotFoundError, ToolError
from mcp.types import (
    CallToolResult,
    InputRequiredResult,
    ListToolsResult,
    PaginatedRequestParams,
    TextContent,
)
from pydantic import AnyHttpUrl, AnyUrl, ValidationError

from vehicle_platform.core.config import Settings
from vehicle_platform.mcp.adapter import Adapter
from vehicle_platform.mcp.auth import ReadTokenVerifier
from vehicle_platform.mcp.config import MCPSettings
from vehicle_platform.mcp.database import ReadOnlyDatabase
from vehicle_platform.mcp.errors import ErrorCode, tool_error
from vehicle_platform.mcp.instrumentation import Instrumentation
from vehicle_platform.mcp.tools import register_tools
from vehicle_platform.observability.telemetry import Telemetry


class SafeMCPServer(MCPServer[None]):
    result_byte_limit: int = 524288
    prediction_evidence_enabled: bool = False
    prediction_vehicle_ids: frozenset[UUID] = frozenset()

    @staticmethod
    def _scopes(request: Any | None) -> frozenset[str]:
        user = getattr(request, "user", None)
        access_token = getattr(user, "access_token", None)
        return frozenset(getattr(access_token, "scopes", ()))

    @classmethod
    def _request_has_prediction_scope(cls, request: Any | None) -> bool:
        return "mcp:prediction-evidence:read" in cls._scopes(request)

    async def _handle_list_tools(
        self,
        ctx: Any,
        params: PaginatedRequestParams | None,
    ) -> ListToolsResult:
        result = await super()._handle_list_tools(ctx, params)
        strict_tools = []
        for tool in result.tools:
            input_schema = dict(tool.input_schema)
            if input_schema.get("type") == "object":
                input_schema["additionalProperties"] = False
            strict_tools.append(tool.model_copy(update={"input_schema": input_schema}))
        result = result.model_copy(update={"tools": strict_tools})
        if not (
            self.prediction_evidence_enabled and self._request_has_prediction_scope(ctx.request)
        ):
            result = result.model_copy(
                update={
                    "tools": [
                        tool for tool in result.tools if tool.name != "get_prediction_evidence"
                    ]
                }
            )
        return result

    @staticmethod
    def public_error(exc: Exception, fallback: ErrorCode) -> ToolError:
        for candidate in (exc, exc.__cause__):
            try:
                message = str(candidate)
                parsed = json.loads(message[message.index("{") :])
                code = ErrorCode(parsed["code"])
                request_id = UUID(parsed["mcp_request_id"])
                if set(parsed) == {"code", "mcp_request_id"}:
                    return tool_error(code, request_id)
            except (ValueError, TypeError, KeyError):
                continue
        return tool_error(fallback, uuid4())

    async def call_tool(
        self,
        name: str,
        arguments: dict[str, Any],
        context: Context[None, Any] | None = None,
    ) -> CallToolResult | InputRequiredResult:
        registered_tool = self._tool_manager.get_tool(name)
        if registered_tool is not None:
            properties = registered_tool.parameters.get("properties", {})
            if not isinstance(properties, dict) or set(arguments) - set(properties):
                raise tool_error(ErrorCode.INVALID_ARGUMENT, uuid4())
        if name == "get_prediction_evidence":
            if not self.prediction_evidence_enabled:
                raise tool_error(ErrorCode.PREDICTION_DISABLED, uuid4())
            request_context = getattr(context, "_request_context", None)
            request = getattr(request_context, "request", None)
            if not self._request_has_prediction_scope(request):
                raise tool_error(ErrorCode.CAPABILITY_REQUIRED, uuid4())
            try:
                selected_vehicle = UUID(str(arguments.get("vehicle_id", "")))
            except ValueError:
                raise tool_error(ErrorCode.INVALID_ARGUMENT, uuid4()) from None
            if selected_vehicle not in self.prediction_vehicle_ids:
                raise tool_error(ErrorCode.NOT_FOUND, uuid4())
        try:
            result = await super().call_tool(name, arguments, context)
            if isinstance(result, CallToolResult) and result.structured_content is not None:
                result.content = [
                    TextContent(
                        type="text",
                        text=json.dumps(result.structured_content, separators=(",", ":")),
                    )
                ]
            if len(result.model_dump_json().encode()) > self.result_byte_limit - min(
                1024, self.result_byte_limit // 10
            ):
                raise tool_error(ErrorCode.RESULT_TOO_LARGE, uuid4())
            return result
        except ToolError as exc:
            raise self.public_error(exc, ErrorCode.INVALID_ARGUMENT) from None
        except ValidationError:
            raise tool_error(ErrorCode.INVALID_ARGUMENT, uuid4()) from None

    async def read_resource(
        self,
        uri: AnyUrl | str,
        context: Context[None, Any] | None = None,
    ) -> Iterable[ReadResourceContents] | InputRequiredResult:
        # Validate identifiers before SDK template validation, which logs rejected
        # input values and complete resource URIs on validation failures.
        match = re.fullmatch(r"vehicle://([^/]+)|(?:session|pull)://([^/]+)/([^/]+)", str(uri))
        if match is None:
            raise ResourceError(str(tool_error(ErrorCode.NOT_FOUND, uuid4())))
        try:
            for identifier in match.groups():
                if identifier is not None:
                    UUID(identifier)
        except ValueError:
            raise ResourceError(str(tool_error(ErrorCode.INVALID_ARGUMENT, uuid4()))) from None
        try:
            return await super().read_resource(uri, context)
        except ResourceNotFoundError:
            raise ResourceError(str(tool_error(ErrorCode.NOT_FOUND, uuid4()))) from None
        except (ResourceError, ValidationError) as exc:
            raise ResourceError(str(self.public_error(exc, ErrorCode.INVALID_ARGUMENT))) from None


def create_server(
    adapter: Adapter, telemetry: Telemetry, config: MCPSettings, *, owns_runtime: bool = False
) -> MCPServer[None]:
    if config.prediction_evidence_enabled and (
        config.transport != "streamable-http"
        or adapter.settings.environment not in {"development", "test"}
        or not adapter.settings.prediction_service_enabled
    ):
        raise ValueError("Prediction evidence MCP requires a controlled authenticated environment")

    @asynccontextmanager
    async def lifespan(server: MCPServer[None]) -> AsyncIterator[None]:
        try:
            yield None
        finally:
            if owns_runtime:
                await adapter.catalog.database.close()
                telemetry.shutdown()

    auth = None
    verifier = None
    if config.transport == "streamable-http":
        auth = AuthSettings(
            issuer_url=AnyHttpUrl(config.issuer_url),
            resource_server_url=AnyHttpUrl(config.resource_url),
            required_scopes=["mcp:read"],
            validate_token_resource=True,
        )
        verifier = ReadTokenVerifier(config, telemetry)
    server = SafeMCPServer(
        "vehicle-platform-mcp",
        version="1.2.0",
        lifespan=lifespan,
        instructions=(
            "Read-only factual automotive evidence. Anomaly detection is not diagnosis. "
            "Observed differences do not establish causation."
        ),
        auth=auth,
        token_verifier=verifier,
    )
    if isinstance(server, SafeMCPServer):
        server.prediction_evidence_enabled = config.prediction_evidence_enabled
        server.prediction_vehicle_ids = frozenset(config.prediction_vehicle_ids)
    server.result_byte_limit = config.max_result_bytes
    instrumentation = Instrumentation(telemetry, config)
    register_tools(
        server,
        adapter,
        instrumentation,
        prediction_enabled=config.prediction_evidence_enabled,
    )

    @server.resource("vehicle://{vehicle_id}", mime_type="application/json")
    async def vehicle(vehicle_id: UUID) -> str:
        """Snapshot of a factual vehicle context record."""

        async def read_vehicle() -> Any:
            return adapter.envelope(
                await adapter.entity("vehicle", vehicle_id, vehicle_id), {"vehicle_id": vehicle_id}
            )

        return (await instrumentation.wrap(read_vehicle)()).model_dump_json()

    @server.resource("session://{vehicle_id}/{session_id}", mime_type="application/json")
    async def session(vehicle_id: UUID, session_id: UUID) -> str:
        """Snapshot of a session; vehicle context must match."""

        async def read_session() -> Any:
            return adapter.envelope(
                await adapter.entity("session", session_id, vehicle_id),
                {"vehicle_id": vehicle_id, "session_id": session_id},
            )

        return (await instrumentation.wrap(read_session)()).model_dump_json()

    @server.resource("pull://{vehicle_id}/{pull_id}", mime_type="application/json")
    async def pull(vehicle_id: UUID, pull_id: UUID) -> str:
        """Snapshot of a detected factual pull with provenance."""

        async def read_pull() -> Any:
            return adapter.envelope(
                await adapter.pull(vehicle_id, pull_id),
                {"vehicle_id": vehicle_id, "pull_id": pull_id},
            )

        return (await instrumentation.wrap(read_pull)()).model_dump_json()

    return server


def runtime() -> tuple[MCPServer[None], Adapter, Telemetry, MCPSettings]:
    config = MCPSettings()
    settings = Settings()
    database = ReadOnlyDatabase(settings)
    telemetry = Telemetry(settings, database, service_name="vehicle-platform-mcp")
    adapter = Adapter(database, settings, telemetry)
    return create_server(adapter, telemetry, config, owns_runtime=True), adapter, telemetry, config
