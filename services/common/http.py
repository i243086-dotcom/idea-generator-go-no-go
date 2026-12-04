"""Shared transport protections owned by Member 1; never logs request secrets."""
from __future__ import annotations

import hmac
from collections.abc import Awaitable, Callable

from fastapi import FastAPI, Header, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from schemas import ErrorDetail, ErrorResponse


class ServiceError(Exception):
    def __init__(self, status: int, code: str, message: str, retryable: bool = False):
        self.status, self.code, self.message, self.retryable = status, code, message, retryable


def internal_auth(token: str) -> Callable[..., Awaitable[None]]:
    if len(token) < 32:
        raise ValueError("INTERNAL_SERVICE_TOKEN must contain at least 32 characters")

    async def verify(x_internal_token: str = Header(default="")) -> None:
        if not hmac.compare_digest(token.encode(), x_internal_token.encode()):
            raise ServiceError(401, "internal_auth_required", "Internal authentication required")
    return verify


def install_errors(app: FastAPI) -> None:
    @app.exception_handler(ServiceError)
    async def service_error(request: Request, exc: ServiceError) -> JSONResponse:
        body = ErrorResponse(error=ErrorDetail(code=exc.code, message=exc.message, retryable=exc.retryable))
        return JSONResponse(body.model_dump(mode="json", exclude_none=True), status_code=exc.status)

    @app.exception_handler(RequestValidationError)
    async def validation_error(request: Request, exc: RequestValidationError) -> JSONResponse:
        # Deliberately omit raw body/errors: validation input can contain a password/token.
        return JSONResponse({"error": {"code": "invalid_input", "message": "Request does not match the API contract", "retryable": False}}, status_code=422)

    @app.exception_handler(HTTPException)
    async def http_error(request: Request, exc: HTTPException) -> JSONResponse:
        return JSONResponse({"error": {"code": "http_error", "message": "Request could not be served", "retryable": False}}, status_code=exc.status_code)
