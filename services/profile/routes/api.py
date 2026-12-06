from typing import Annotated

from fastapi import APIRouter, Header, Query, Response

from schemas import (
    Credentials,
    InternalDeepSearchDecision,
    InternalRerunInput,
    LoginResponse,
    ProfileUpdate,
    RecoveryRunPage,
    RunCreateRequest,
    RunPatch,
    RunRecord,
    StudentProfile,
    UserResponse,
    VerifyRequest,
)
from services.profile.service.application import Application


def router(service: Application) -> APIRouter:
    routes = APIRouter(prefix="/internal")

    @routes.post("/auth/register", response_model=UserResponse, status_code=201)
    def register(body: Credentials) -> UserResponse:
        return UserResponse(user_id=service.register(body))

    @routes.post("/auth/login", response_model=LoginResponse)
    def login(body: Credentials) -> LoginResponse:
        return service.login(body)

    @routes.post("/auth/verify", response_model=UserResponse)
    def verify(body: VerifyRequest) -> UserResponse:
        return UserResponse(user_id=service.verify(body.access_token))

    @routes.get("/profiles/{user_id}", response_model=StudentProfile)
    def get_profile(user_id: str, response: Response) -> StudentProfile:
        profile, hit = service.get_profile(user_id)
        response.headers["X-Cache"] = "HIT" if hit else "MISS"
        return profile

    @routes.put("/profiles/{user_id}", response_model=StudentProfile)
    def put_profile(user_id: str, body: ProfileUpdate) -> StudentProfile:
        return service.update_profile(user_id, body)

    @routes.post("/runs", response_model=RunRecord, status_code=201)
    def create_run(body: RunCreateRequest, response: Response, idempotency_key: Annotated[str, Header(min_length=1, max_length=128, pattern=r"^[A-Za-z0-9_.:-]+$")]) -> RunRecord:
        run, created = service.create_run(body, idempotency_key)
        response.status_code = 201 if created else 200
        return run

    @routes.get("/recovery/runs", response_model=RecoveryRunPage)
    def recovery_runs(cursor: str | None = Query(default=None, max_length=128), limit: int = Query(default=100, ge=1, le=100)) -> RecoveryRunPage:
        records, next_cursor = service.recovery_runs(cursor, limit)
        return RecoveryRunPage(records=records, next_cursor=next_cursor)

    @routes.get("/users/{user_id}/runs", response_model=list[RunRecord])
    def user_runs(user_id: str) -> list[RunRecord]:
        return service.user_runs(user_id)

    @routes.get("/runs/{run_id}", response_model=RunRecord)
    def get_run(run_id: str, user_id: Annotated[str, Query(min_length=1, max_length=128)]) -> RunRecord:
        return service.get_run(run_id, user_id)

    @routes.post("/runs/{run_id}/versions", response_model=RunRecord, status_code=201)
    def create_version(run_id: str, body: InternalRerunInput, response: Response,
                       idempotency_key: Annotated[str, Header(min_length=1, max_length=128)]) -> RunRecord:
        record, created = service.create_version(run_id, body, idempotency_key)
        response.status_code = 201 if created else 200
        return record

    @routes.post("/runs/{run_id}/deep-search-decision")
    def decide_deep_search(run_id: str, body: InternalDeepSearchDecision) -> dict[str, bool]:
        return {"created": service.decide_deep_search(run_id, body)}

    @routes.patch("/runs/{run_id}", response_model=RunRecord)
    def patch_run(run_id: str, body: RunPatch, user_id: Annotated[str, Query(min_length=1, max_length=128)]) -> RunRecord:
        return service.patch_run(run_id, user_id, body)

    return routes
