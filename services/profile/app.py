from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from redis import Redis
from redis.exceptions import RedisError
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from services.common.http import ServiceError, install_errors, internal_auth
from services.profile.config import Settings
from services.profile.database import database
from services.profile.routes.api import router
from services.profile.service.application import Application


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    engine, sessions = database(settings.database_url)
    cache = Redis.from_url(settings.redis_url, decode_responses=True, socket_timeout=2, socket_connect_timeout=2)
    service = Application(sessions, cache, settings)
    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()
        cache.close()

    app = FastAPI(title="M2 Profile, Session and Cache", docs_url=None, redoc_url=None, lifespan=lifespan)
    app.state.service, app.state.engine, app.state.cache = service, engine, cache
    install_errors(app)
    app.include_router(router(service), dependencies=[Depends(internal_auth(settings.internal_service_token.get_secret_value()))])

    @app.exception_handler(SQLAlchemyError)
    async def database_error(request: Request, exc: SQLAlchemyError) -> JSONResponse:
        return JSONResponse({"error": {"code": "database_unavailable", "message": "Storage unavailable", "retryable": True}}, status_code=503)

    @app.get("/health")
    def health() -> dict[str, str]:
        return {"status": "alive"}

    @app.get("/ready")
    def ready() -> dict[str, str]:
        try:
            with engine.connect() as connection:
                revision = connection.scalar(text("SELECT version_num FROM alembic_version"))
                connection.execute(text("SELECT 1 FROM users LIMIT 1"))
                extension = connection.scalar(text("SELECT extversion FROM pg_extension WHERE extname='vector'"))
                if revision != "p1_0001" or not extension:
                    raise ServiceError(503, "schema_not_ready", "Required database migration/extension unavailable", True)
            if not cache.ping():
                raise RedisError("not ready")
        except (SQLAlchemyError, RedisError):
            raise ServiceError(503, "dependency_unavailable", "Database or cache unavailable", True) from None
        return {"status": "ready"}

    return app
