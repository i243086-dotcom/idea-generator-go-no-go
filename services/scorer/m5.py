"""Authenticated M5 adapter; hosted provider egress remains inside the tools service."""

import re
from urllib.parse import urlparse

import httpx

from services.scorer.core import Generation


class HostedInferenceError(RuntimeError):
    def __init__(self, safe_code: str):
        self.safe_code = safe_code
        super().__init__(safe_code)


class M5Backend:
    def __init__(
        self,
        endpoint: str,
        token: str,
        *,
        approved: bool = False,
        client: httpx.Client | None = None,
    ):
        parsed = urlparse(endpoint)
        if (
            not approved
            or len(token) < 32
            or parsed.scheme != "http"
            or not parsed.hostname
            or "." in parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
        ):
            raise ValueError("approved internal M5 service URL and token required")
        self.endpoint = endpoint
        self.token = token
        self.client = client or httpx.Client(timeout=45, follow_redirects=False, trust_env=False)

    def ready(self) -> bool:
        # Availability is determined by actual inference, never claimed from this flag.
        return True

    def generate(self, messages: list[dict[str, str]], *, run_id: str | None = None) -> Generation:
        if not run_id:
            raise ValueError("M5 budget correlation requires run_id")
        try:
            response = self.client.post(
                self.endpoint,
                headers={"X-Internal-Token": self.token},
                json={
                    "contract_version": "m10-fallback-proposal-v1",
                    "run_id": run_id,
                    "messages": messages,
                    "max_output_tokens": 768,
                },
            )
            if response.status_code != 200:
                code = response.json().get("error", {}).get("code", "upstream_error")
                if not isinstance(code, str) or not re.fullmatch(r"[a-z0-9_]{1,64}", code):
                    code = "upstream_error"
                raise HostedInferenceError("m5_" + code)
            data = response.json()
            if not isinstance(data["text"], str) or not isinstance(data["model"], str):
                raise ValueError("invalid M5 output")
            return Generation(
                data["text"],
                data["model"],
                data.get("tokens_in"),
                data.get("tokens_out"),
                data.get("cost_usd"),
            )
        except (httpx.HTTPError, KeyError, ValueError, TypeError):
            raise HostedInferenceError("m5_transport_or_response_error") from None
