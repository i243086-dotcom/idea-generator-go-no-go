from __future__ import annotations

import json
import time
from collections import Counter
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated, Any, TypeVar

import httpx
from fastapi import FastAPI, Header, Path, Request, Response
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, ValidationError

from schemas import (
    Claim,
    ClaimCheckResponse,
    Credentials,
    DeepSearchDecision,
    DeepSearchOutcome,
    DiscoverInput,
    DiscoverResponse,
    ErrorResponse,
    InternalDeepSearchDecision,
    InternalDiscoverInput,
    InternalRerunInput,
    InternalValidateInput,
    LoginResponse,
    ProfileUpdate,
    RerunInput,
    RunRecord,
    RunStart,
    SearchResponse,
    StudentProfile,
    UserResponse,
    ValidateInput,
)
from services.common.http import ServiceError, install_errors
from services.gateway.config import Settings

T = TypeVar("T", bound=BaseModel)
Id = Annotated[str, Path(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")]
Key = Annotated[str, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")]


class RateLimiter:
    """Bounded per-process fixed windows; no forwarded client-address trust."""

    def __init__(self) -> None:
        self.windows: dict[tuple[str, str], tuple[int, int]] = {}

    def allow(self, client: str, group: str, limit: int) -> bool:
        window = int(time.monotonic() // 60)
        if len(self.windows) >= 10000:
            self.windows = {key: value for key, value in self.windows.items() if value[0] == window}
        key = (client, group)
        if key not in self.windows and len(self.windows) >= 10000:
            return False
        old_window, count = self.windows.get(key, (window, 0))
        count = count if old_window == window else 0
        self.windows[key] = (window, count + 1)
        return count < limit


def create_app(
    settings: Settings | None = None, transport: httpx.AsyncBaseTransport | None = None
) -> FastAPI:
    settings = settings or Settings()
    metrics: Counter[str] = Counter()
    limiter = RateLimiter()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        async with httpx.AsyncClient(
            timeout=httpx.Timeout(30, connect=5),
            transport=transport,
            follow_redirects=False,
            limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
        ) as client:
            app.state.client = client
            yield

    app = FastAPI(title="M1 API Gateway", lifespan=lifespan, docs_url=None, redoc_url=None)
    install_errors(app)

    @app.middleware("http")
    async def bounded_requests(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        metrics["requests"] += 1
        if request.url.path not in ("/health", "/ready"):
            client_ip = request.client.host if request.client else "unknown"
            group = "auth" if request.url.path.startswith("/auth/") else "api"
            limit = (
                settings.auth_limit_per_minute
                if group == "auth"
                else settings.rate_limit_per_minute
            )
            if not limiter.allow(client_ip, group, limit):
                metrics["rate_limited"] += 1
                from fastapi.responses import JSONResponse

                return JSONResponse(
                    {
                        "error": {
                            "code": "rate_limited",
                            "message": "Too many requests; try again shortly",
                            "retryable": True,
                        }
                    },
                    status_code=429,
                    headers={"Retry-After": "60"},
                )
            length = request.headers.get("content-length")
            if length and (not length.isdecimal() or int(length) > 65536):
                from fastapi.responses import JSONResponse

                return JSONResponse(
                    {
                        "error": {
                            "code": "request_too_large",
                            "message": "Request body exceeds limit",
                            "retryable": False,
                        }
                    },
                    status_code=413,
                )
        if request.method in ("POST", "PUT", "PATCH"):
            chunks = []
            size = 0
            async for chunk in request.stream():
                size += len(chunk)
                if size > 65536:
                    from fastapi.responses import JSONResponse

                    return JSONResponse(
                        {
                            "error": {
                                "code": "request_too_large",
                                "message": "Request body exceeds limit",
                                "retryable": False,
                            }
                        },
                        status_code=413,
                    )
                chunks.append(chunk)
            request._body = b"".join(chunks)
        response = await call_next(request)
        if response.status_code >= 400:
            metrics["errors"] += 1
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    def base(service: str) -> str:
        return str(
            settings.profile_url if service == "profile" else settings.orchestrator_url
        ).rstrip("/")

    async def upstream(
        service: str,
        method: str,
        path: str,
        *,
        json: object = None,
        headers: dict[str, str] | None = None,
        params: dict[str, str] | None = None,
    ) -> httpx.Response:
        internal_headers = {
            "X-Internal-Token": settings.internal_service_token.get_secret_value()
        } | (headers or {})
        try:
            client: httpx.AsyncClient = app.state.client
            response = await client.request(
                method, base(service) + path, headers=internal_headers, json=json, params=params
            )
        except httpx.TimeoutException:
            raise ServiceError(504, "upstream_timeout", "Service timed out", True) from None
        except httpx.HTTPError:
            raise ServiceError(
                503, "upstream_unavailable", "Required service is unavailable", True
            ) from None
        check_status(response)
        return response

    def check_status(response: httpx.Response) -> None:
        if response.is_success:
            return
        try:
            error = ErrorResponse.model_validate_json(response.content).error
            # Only canonical error fields pass; upstream diagnostics/secrets never leak.
            raise ServiceError(
                response.status_code if 400 <= response.status_code < 600 else 502,
                error.code,
                error.message,
                error.retryable,
            )
        except ValidationError:
            raise ServiceError(
                502, "invalid_upstream_response", "Service returned an invalid response", True
            ) from None

    def decode(response: httpx.Response, model: type[T]) -> T:
        try:
            return model.model_validate_json(response.content)
        except ValidationError:
            raise ServiceError(
                502, "invalid_upstream_response", "Service returned an invalid response", True
            ) from None

    async def identity(authorization: str) -> str:
        scheme, _, token = authorization.partition(" ")
        if scheme.lower() != "bearer" or not token or len(token) > 4096:
            raise ServiceError(401, "authentication_required", "Log in to continue")
        result = await upstream(
            "profile", "POST", "/internal/auth/verify", json={"access_token": token}
        )
        return decode(result, UserResponse).user_id

    @app.post("/auth/register", response_model=UserResponse, status_code=201)
    async def register(body: Credentials) -> UserResponse:
        return decode(
            await upstream(
                "profile",
                "POST",
                "/internal/auth/register",
                json={"email": str(body.email), "password": body.password.get_secret_value()},
            ),
            UserResponse,
        )

    @app.post("/auth/login", response_model=LoginResponse)
    async def login(body: Credentials) -> LoginResponse:
        return decode(
            await upstream(
                "profile",
                "POST",
                "/internal/auth/login",
                json={"email": str(body.email), "password": body.password.get_secret_value()},
            ),
            LoginResponse,
        )

    @app.get("/profile", response_model=StudentProfile)
    async def get_profile(
        response: Response, authorization: str = Header(default="")
    ) -> StudentProfile:
        user_id = await identity(authorization)
        upstream_response = await upstream("profile", "GET", f"/internal/profiles/{user_id}")
        if upstream_response.headers.get("X-Cache") in ("HIT", "MISS"):
            response.headers["X-Cache"] = upstream_response.headers["X-Cache"]
        profile = decode(upstream_response, StudentProfile)
        if profile.user_id != user_id:
            raise ServiceError(
                502, "upstream_identity_mismatch", "Service returned an invalid profile", True
            )
        return profile

    @app.put("/profile", response_model=StudentProfile)
    async def put_profile(
        body: ProfileUpdate, authorization: str = Header(default="")
    ) -> StudentProfile:
        user_id = await identity(authorization)
        return decode(
            await upstream(
                "profile", "PUT", f"/internal/profiles/{user_id}", json=body.model_dump(mode="json")
            ),
            StudentProfile,
        )

    @app.post("/validate", response_model=RunStart, status_code=202)
    async def validate(
        body: ValidateInput, idempotency_key: Key, authorization: str = Header(default="")
    ) -> RunStart:
        user_id = await identity(authorization)
        internal = InternalValidateInput(user_id=user_id, **body.model_dump())
        return decode(
            await upstream(
                "orchestrator",
                "POST",
                "/internal/validate",
                json=internal.model_dump(mode="json"),
                headers={"Idempotency-Key": idempotency_key},
            ),
            RunStart,
        )

    @app.post("/discover", response_model=DiscoverResponse)
    async def discover(body: DiscoverInput, authorization: str = Header(default="")) -> DiscoverResponse:
        user_id = await identity(authorization)
        response = await upstream(
            "orchestrator", "POST", "/internal/discover",
            json=InternalDiscoverInput(
                user_id=user_id, **body.model_dump()
            ).model_dump(mode="json"),
        )
        return decode(response, DiscoverResponse)

    @app.post("/runs/{run_id}/rerun", response_model=RunStart, status_code=202)
    async def rerun(run_id: Id, body: RerunInput, idempotency_key: Key,
                    authorization: str = Header(default="")) -> RunStart:
        user_id = await identity(authorization)
        response = await upstream(
            "orchestrator", "POST", f"/internal/runs/{run_id}/rerun",
            json=InternalRerunInput(user_id=user_id, **body.model_dump()).model_dump(mode="json"),
            headers={"Idempotency-Key": idempotency_key},
        )
        return decode(response, RunStart)

    @app.post("/runs/{run_id}/deep-search", response_model=DeepSearchOutcome)
    async def deep_search(run_id: Id, body: DeepSearchDecision,
                          authorization: str = Header(default="")) -> DeepSearchOutcome:
        user_id = await identity(authorization)
        response = await upstream(
            "orchestrator", "POST", f"/internal/runs/{run_id}/deep-search",
            json=InternalDeepSearchDecision(user_id=user_id, **body.model_dump()).model_dump(mode="json"),
        )
        return decode(response, DeepSearchOutcome)

    @app.get("/runs/{run_id}", response_model=RunRecord)
    async def get_run(run_id: Id, authorization: str = Header(default="")) -> RunRecord:
        user_id = await identity(authorization)
        record = decode(
            await upstream(
                "orchestrator", "GET", f"/internal/runs/{run_id}", params={"user_id": user_id}
            ),
            RunRecord,
        )
        if record.user_id != user_id or record.run_id != run_id:
            raise ServiceError(
                502, "upstream_identity_mismatch", "Service returned an invalid run", True
            )
        return record

    @app.get("/history", response_model=list[RunRecord])
    async def history(authorization: str = Header(default="")) -> list[RunRecord]:
        user_id = await identity(authorization)
        response = await upstream("profile", "GET", f"/internal/users/{user_id}/runs")
        try:
            records = [RunRecord.model_validate(item) for item in response.json()]
        except (ValueError, TypeError):
            raise ServiceError(502, "invalid_upstream_response", "Invalid history response") from None
        if any(record.user_id != user_id for record in records):
            raise ServiceError(502, "upstream_identity_mismatch", "Invalid history ownership")
        return records

    @app.get("/runs/{run_id}/events")
    async def events(
        run_id: Id,
        authorization: str = Header(default=""),
        last_event_id: Annotated[str | None, Header(max_length=128)] = None,
    ) -> StreamingResponse:
        user_id = await identity(authorization)
        headers = {"X-Internal-Token": settings.internal_service_token.get_secret_value()}
        if last_event_id is not None:
            if not last_event_id.isdecimal():
                raise ServiceError(
                    422, "invalid_event_id", "Last-Event-ID must be a nonnegative integer"
                )
            headers["Last-Event-ID"] = last_event_id
        client: httpx.AsyncClient = app.state.client
        request = client.build_request(
            "GET",
            base("orchestrator") + f"/internal/runs/{run_id}/events",
            params={"user_id": user_id},
            headers=headers,
        )
        try:
            response = await client.send(request, stream=True)
        except httpx.TimeoutException:
            raise ServiceError(
                504, "upstream_timeout", "Progress service timed out", True
            ) from None
        except httpx.HTTPError:
            raise ServiceError(
                503, "upstream_unavailable", "Progress service unavailable", True
            ) from None
        if not response.is_success:
            await response.aread()
            await response.aclose()
            check_status(response)
        if not response.headers.get("content-type", "").startswith("text/event-stream"):
            await response.aclose()
            raise ServiceError(502, "invalid_event_stream", "Invalid progress response", True)

        async def stream() -> AsyncIterator[bytes]:
            try:
                async for chunk in response.aiter_bytes():
                    yield chunk
            except httpx.HTTPError:
                error = json.dumps(
                    {
                        "error": {
                            "code": "stream_interrupted",
                            "message": "Progress connection interrupted; reconnect",
                            "retryable": True,
                        }
                    }
                )
                yield f"event: error\ndata: {error}\n\n".encode()
            finally:
                await response.aclose()

        return StreamingResponse(
            stream(),
            media_type="text/event-stream",
            headers={"X-Accel-Buffering": "no", "Cache-Control": "no-store"},
        )

    @app.get("/runs/{run_id}/evidence", response_model=SearchResponse)
    async def evidence(run_id: Id, authorization: str = Header(default="")) -> SearchResponse:
        user_id = await identity(authorization)
        return decode(
            await upstream(
                "orchestrator",
                "GET",
                f"/internal/runs/{run_id}/evidence",
                params={"user_id": user_id},
            ),
            SearchResponse,
        )

    @app.post("/runs/{run_id}/challenge", response_model=ClaimCheckResponse)
    async def challenge(
        run_id: Id, body: Claim, authorization: str = Header(default="")
    ) -> ClaimCheckResponse:
        user_id = await identity(authorization)
        return decode(await upstream(
            "orchestrator", "POST", f"/internal/runs/{run_id}/challenge",
            params={"user_id": user_id}, json=body.model_dump(mode="json"),
        ), ClaimCheckResponse)

    @app.get("/runs/{run_id}/whatif")
    async def whatif(run_id: Id, authorization: str = Header(default="")) -> dict[str, Any]:
        user_id = await identity(authorization)
        result = await upstream("orchestrator", "GET", f"/internal/runs/{run_id}/whatif",
                                params={"user_id": user_id})
        data: dict[str, Any] = result.json()
        return data

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/ready")
    async def ready() -> dict[str, str]:
        for service in ("profile", "orchestrator"):
            await upstream(service, "GET", "/ready")
        return {"status": "ready"}

    @app.get("/metrics")
    async def metrics_endpoint() -> dict[str, int]:
        return {key: metrics[key] for key in ("requests", "errors", "rate_limited")}

    return app
