"""Redact credential-shaped nested fields and configured secret values before trace storage."""
from pydantic import JsonValue

SENSITIVE = {"authorization", "x_internal_token", "access_token", "password", "password_hash",
             "api_key", "secret", "jwt_secret", "internal_service_token", "cookie", "set_cookie"}


def redact(value: JsonValue, secrets: list[str]) -> JsonValue:
    if isinstance(value, dict):
        return {key: "[REDACTED]" if key.lower().replace("-", "_") in SENSITIVE else redact(item, secrets)
                for key, item in value.items()}
    if isinstance(value, list):
        return [redact(item, secrets) for item in value]
    if isinstance(value, str):
        for secret in secrets:
            if secret:
                value = value.replace(secret, "[REDACTED]")
    return value
