from __future__ import annotations

import hashlib
import json
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt
from pwdlib import PasswordHash
from pydantic import ValidationError
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

from schemas import (
    Credentials,
    InternalDeepSearchDecision,
    InternalRerunInput,
    LoginResponse,
    ProfileUpdate,
    RunCreateRequest,
    RunPatch,
    RunRecord,
    StudentProfile,
)
from services.common.http import ServiceError
from services.profile.config import Settings
from services.profile.models.tables import (
    Approval,
    Conversation,
    DimensionRow,
    Idea,
    IdeaVersion,
    Profile,
    Run,
    SessionToken,
    TraceIndex,
    User,
    VerdictRow,
)
from services.profile.repositories.store import Repository

TRANSITIONS = {
    "queued": {"running", "failed", "cancelled"},
    "running": {"awaiting_answer", "awaiting_approval", "completed", "failed", "cancelled"},
    "awaiting_answer": {"running", "failed", "cancelled"},
    "awaiting_approval": {"running", "failed", "cancelled"},
    "completed": set(), "failed": set(), "cancelled": set(),
}


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


def identifier(prefix: str) -> str:
    return prefix + "_" + secrets.token_hex(16)


class Application:
    def __init__(self, sessions: sessionmaker[Session], cache: Redis[Any], settings: Settings):
        self.sessions, self.cache, self.settings = sessions, cache, settings
        self.passwords = PasswordHash.recommended()
        self.dummy_hash = self.passwords.hash(secrets.token_urlsafe(24))

    def register(self, credentials: Credentials) -> str:
        hashed = self.passwords.hash(credentials.password.get_secret_value())
        user_id = identifier("u")
        try:
            with self.sessions.begin() as session:
                session.add(User(id=user_id, email=str(credentials.email).lower(), password_hash=hashed, created_at=utcnow()))
        except IntegrityError:
            raise ServiceError(409, "account_exists", "An account with this email already exists") from None
        return user_id

    def login(self, credentials: Credentials) -> LoginResponse:
        with self.sessions.begin() as session:
            user = Repository(session).user_by_email(str(credentials.email).lower())
            verified = self.passwords.verify(credentials.password.get_secret_value(), user.password_hash if user else self.dummy_hash)
            if not user or not verified:
                raise ServiceError(401, "invalid_credentials", "Invalid email or password")
            now = utcnow()
            expires = now + timedelta(seconds=self.settings.token_ttl_seconds)
            session_id = identifier("session")
            session.add(SessionToken(id=session_id, user_id=user.id, expires_at=expires))
            token = jwt.encode({"sub": user.id, "jti": session_id, "iat": now, "exp": expires, "iss": "idea-profile", "aud": "idea-gateway"}, self.settings.jwt_secret.get_secret_value(), algorithm="HS256")
            return LoginResponse(access_token=token, expires_in=self.settings.token_ttl_seconds)

    def verify(self, token: str) -> str:
        try:
            payload = jwt.decode(token, self.settings.jwt_secret.get_secret_value(), algorithms=["HS256"], audience="idea-gateway", issuer="idea-profile", options={"require": ["exp", "iat", "sub", "jti"]})
            with self.sessions() as session:
                stored = session.get(SessionToken, payload["jti"])
                if not stored or stored.user_id != payload["sub"] or Repository(session).user(stored.user_id) is None:
                    raise ValueError("invalid session")
                expiry = stored.expires_at.replace(tzinfo=timezone.utc) if stored.expires_at.tzinfo is None else stored.expires_at
                if expiry <= utcnow():
                    raise ValueError("expired session")
                return stored.user_id
        except (jwt.PyJWTError, ValueError, KeyError, TypeError):
            raise ServiceError(401, "invalid_token", "Authentication expired or invalid") from None

    def get_profile(self, user_id: str) -> tuple[StudentProfile, bool]:
        # DB version/ownership remains authoritative on every read; Redis only avoids JSON hydration.
        with self.sessions() as session:
            profile = Repository(session).profile(user_id)
            if profile is None:
                raise ServiceError(404, "profile_missing", "Create a profile first")
            key = f"profile:v1:{user_id}:{profile.version}"
            try:
                cached = self.cache.get(key)
                if cached:
                    result = StudentProfile.model_validate_json(cached)
                    if result.user_id == user_id and result.profile_version == profile.version:
                        return result, True
            except (RedisError, ValidationError):
                pass
            result = StudentProfile.model_validate(profile.data)
            try:
                self.cache.setex(key, self.settings.profile_cache_ttl_seconds, result.model_dump_json())
            except RedisError:
                pass  # cache failure never loses authoritative data
            return result, False

    def update_profile(self, user_id: str, update: ProfileUpdate) -> StudentProfile:
        with self.sessions.begin() as session:
            repo = Repository(session)
            if repo.user(user_id, lock=True) is None:
                raise ServiceError(404, "user_missing", "User not found")
            stored = repo.profile(user_id)
            current = stored.version if stored else 0
            if update.expected_version != current:
                raise ServiceError(409, "profile_version_conflict", "Profile changed; reload before saving")
            result = StudentProfile(user_id=user_id, profile_version=current + 1, **update.model_dump(exclude={"expected_version"}))
            if stored:
                stored.version, stored.data = result.profile_version, result.model_dump(mode="json")
            else:
                session.add(Profile(user_id=user_id, version=1, data=result.model_dump(mode="json")))
        return result

    def create_run(self, request: RunCreateRequest, key: str) -> tuple[RunRecord, bool]:
        digest = hashlib.sha256(json.dumps(request.model_dump(mode="json"), sort_keys=True, separators=(",", ":")).encode()).hexdigest()
        with self.sessions.begin() as session:
            repo = Repository(session)
            # Serialize per-user creation, including first-key races, inside one transaction.
            if repo.user(request.user_id, lock=True) is None:
                raise ServiceError(404, "user_missing", "User not found")
            existing = repo.idempotent_run(request.user_id, key)
            if existing:
                if existing.payload_hash != digest:
                    raise ServiceError(409, "idempotency_conflict", "Idempotency key was used with a different request")
                return RunRecord.model_validate(existing.data), False
            profile = repo.profile(request.user_id)
            if profile is None:
                raise ServiceError(404, "profile_missing", "Create a profile first")
            if profile.version != request.profile_version:
                raise ServiceError(409, "profile_version_conflict", "Profile changed; reload before starting a run")
            now, idea_id, run_id = utcnow(), identifier("idea"), identifier("run")
            record = RunRecord(run_id=run_id, user_id=request.user_id, idea_id=idea_id, version=1, idea_text=request.idea_text, title=request.title or "Untitled idea", profile=StudentProfile.model_validate(profile.data), state="queued", result=None, error=None, created_at=now, updated_at=now)
            session.add(Idea(id=idea_id, user_id=request.user_id, title=record.title, source="own"))
            session.flush()
            session.add(IdeaVersion(idea_id=idea_id, version=1, text=request.idea_text, created_at=now))
            session.flush()
            session.add(Run(id=run_id, user_id=request.user_id, idea_id=idea_id, version=1, state="queued", idempotency_key=key, payload_hash=digest, data=record.model_dump(mode="json")))
            session.flush()
            session.add(Conversation(idea_id=idea_id, turns=[{"role": "user", "content": request.idea_text}]))
            session.add(TraceIndex(run_id=run_id, data={"status": "queued", "cost_usd": None, "latency_ms": None}))
            return record, True

    def get_run(self, run_id: str, user_id: str) -> RunRecord:
        with self.sessions() as session:
            row = Repository(session).owned_run(run_id, user_id)
            if row is None:
                raise ServiceError(404, "run_missing", "Run not found")
            return RunRecord.model_validate(row.data)

    def create_version(self, prior_run_id: str, request: InternalRerunInput, key: str) -> tuple[RunRecord, bool]:
        from sqlalchemy import func, select

        digest = hashlib.sha256(json.dumps({"prior_run_id": prior_run_id, **request.model_dump(mode="json")}, sort_keys=True).encode()).hexdigest()
        with self.sessions.begin() as session:
            repo = Repository(session)
            if repo.user(request.user_id, lock=True) is None:
                raise ServiceError(404, "user_missing", "User not found")
            existing = repo.idempotent_run(request.user_id, key)
            if existing:
                if existing.payload_hash != digest:
                    raise ServiceError(409, "idempotency_conflict", "Key was used with different content")
                return RunRecord.model_validate(existing.data), False
            prior = repo.owned_run(prior_run_id, request.user_id, lock=True)
            if prior is None:
                raise ServiceError(404, "run_missing", "Run not found")
            original = RunRecord.model_validate(prior.data)
            if " ".join(original.idea_text.split()) == " ".join(request.idea_text.split()):
                raise ServiceError(422, "unchanged_revision", "Provide a result-changing clarification or revision")
            if original.state != "completed":
                raise ServiceError(409, "run_not_completed", "Only completed runs can be revised")
            profile = repo.profile(request.user_id)
            if profile is None or profile.version != request.profile_version:
                raise ServiceError(409, "profile_version_conflict", "Reload your profile and retry")
            latest = session.scalar(select(func.max(IdeaVersion.version)).where(IdeaVersion.idea_id == original.idea_id)) or 0
            if prior.version != latest:
                raise ServiceError(409, "stale_idea_version", "Revise the latest idea version")
            now, run_id = utcnow(), identifier("run")
            record = RunRecord(
                run_id=run_id, user_id=request.user_id, idea_id=original.idea_id,
                version=latest + 1, idea_text=request.idea_text, title=original.title,
                profile=StudentProfile.model_validate(profile.data), state="queued",
                result=None, error=None, created_at=now, updated_at=now,
            )
            session.add(IdeaVersion(idea_id=original.idea_id, version=record.version, text=record.idea_text, created_at=now))
            session.flush()
            session.add(Run(id=run_id, user_id=request.user_id, idea_id=record.idea_id, version=record.version,
                            state="queued", idempotency_key=key, payload_hash=digest,
                            data=record.model_dump(mode="json")))
            session.add(TraceIndex(run_id=run_id, data={"status": "queued", "revision_reason": request.reason}))
            conversation = session.get(Conversation, record.idea_id)
            if conversation:
                conversation.turns = [*conversation.turns, {"role": "user", "content": request.idea_text,
                                                            "reason": request.reason, "version": record.version}]
            return record, True

    def decide_deep_search(self, run_id: str, request: InternalDeepSearchDecision) -> bool:
        with self.sessions.begin() as session:
            run = Repository(session).owned_run(run_id, request.user_id, lock=True)
            if run is None:
                raise ServiceError(404, "run_missing", "Run not found")
            if run.state != "completed":
                raise ServiceError(409, "run_not_completed", "Complete validation before deep search")
            prior = session.get(Approval, (run_id, "deep_search"))
            decision = request.model_dump(mode="json")
            if prior is not None:
                if prior.decision != decision:
                    raise ServiceError(409, "approval_conflict", "Deep-search decision is already recorded")
                return False
            session.add(Approval(run_id=run_id, action="deep_search", decision=decision))
            return True

    def recovery_runs(self, cursor: str | None, limit: int) -> tuple[list[RunRecord], str | None]:
        from sqlalchemy import select
        with self.sessions() as session:
            query = select(Run).where(Run.state.in_(["queued", "running"]))
            if cursor:
                query = query.where(Run.id > cursor)
            rows = list(session.scalars(query.order_by(Run.id).limit(limit + 1)))
            records = [RunRecord.model_validate(row.data) for row in rows[:limit]]
            return records, records[-1].run_id if len(rows) > limit else None

    def user_runs(self, user_id: str, limit: int = 50) -> list[RunRecord]:
        from sqlalchemy import select
        with self.sessions() as session:
            rows = session.scalars(select(Run).where(Run.user_id == user_id).order_by(Run.id.desc()).limit(limit))
            return [RunRecord.model_validate(row.data) for row in rows]

    def patch_run(self, run_id: str, user_id: str, patch: RunPatch) -> RunRecord:
        with self.sessions.begin() as session:
            row = Repository(session).owned_run(run_id, user_id, lock=True)
            if row is None:
                raise ServiceError(404, "run_missing", "Run not found")
            if row.state != patch.expected_state or patch.state not in TRANSITIONS[row.state]:
                raise ServiceError(409, "run_state_conflict", "Run transition conflicts with current state")
            record = RunRecord.model_validate(row.data)
            if patch.result and (patch.result.idea_id, patch.result.version, patch.result.run_id) != (record.idea_id, record.version, record.run_id):
                raise ServiceError(409, "result_identity_conflict", "Verdict identity differs from its run")
            record = RunRecord.model_validate(record.model_dump() | {"state": patch.state, "result": patch.result, "error": patch.error, "updated_at": utcnow()})
            row.state, row.data = patch.state, record.model_dump(mode="json")
            if record.result:
                session.add(VerdictRow(run_id=run_id, idea_id=record.idea_id, version=record.version, verdict=record.result.verdict, data=record.result.model_dump(mode="json")))
                session.flush()
                for score in record.result.scores:
                    session.add(DimensionRow(run_id=run_id, dimension=score.dimension, status=score.status, data=score.model_dump(mode="json")))
            index = session.get(TraceIndex, run_id)
            if index:
                index.data = index.data | {"status": patch.state}
            return record
