"""Authenticated independent M10 application; unavailable artifacts never report ready."""

from __future__ import annotations

import os
import threading
from pathlib import Path

from fastapi import Depends, FastAPI, Header
from fastapi.responses import JSONResponse

from schemas.models import DimensionResult
from services.common.http import ServiceError, install_errors, internal_auth
from services.scorer.contracts import ScoreRequest
from services.scorer.core import LlamaBackend, Scorer
from services.scorer.m5 import M5Backend


def create_app(scorer: Scorer | None = None, token: str | None = None) -> FastAPI:
    app = FastAPI(title="M10 Scorer", version="m10-v1")
    install_errors(app)
    secret = token if token is not None else os.getenv("INTERNAL_SERVICE_TOKEN", "")
    verify = internal_auth(secret) if len(secret) >= 32 else None
    engine = scorer
    engine_lock = threading.Lock()

    def authenticate(x_internal_token: str = Header(default="")) -> None:
        import hmac

        if verify is None or not hmac.compare_digest(secret.encode(), x_internal_token.encode()):
            raise ServiceError(401, "internal_auth_required", "Internal authentication required")

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "alive"}

    def get_engine() -> Scorer:
        nonlocal engine
        with engine_lock:
            if engine is None:
                fallback = None
                if os.getenv("M5_SCORING_CONTRACT_APPROVED") == "1":
                    fallback = M5Backend(os.getenv("M5_SCORING_URL", ""), secret, approved=True)
                engine = Scorer(
                    LlamaBackend(
                        Path(os.getenv("SCORER_MANIFEST", "/models/manifest.json")),
                        mode=os.getenv("SCORER_MODEL_MODE", "finetuned"),
                    ),
                    Path(os.getenv("RUBRIC_DIR", "rubrics")),
                    fallback=fallback,
                )
        return engine

    @app.get("/ready")
    def ready() -> JSONResponse:
        try:
            active = get_engine()
            ok = verify is not None and active.ready()
        except ValueError:
            ok = False
        return JSONResponse({"ready": ok}, status_code=200 if ok else 503)

    @app.post("/score", response_model=DimensionResult, dependencies=[Depends(authenticate)])
    def score(request: ScoreRequest) -> DimensionResult:
        try:
            return get_engine().score(request)
        except (OSError, ValueError):
            raise ServiceError(
                409, "rubric_mismatch", "Approved rubric unavailable or mismatched"
            ) from None

    return app


app = create_app()
