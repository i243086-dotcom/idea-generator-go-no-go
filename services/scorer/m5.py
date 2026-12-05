"""Configurable internal adapter; no guessed endpoint and no direct provider egress.

Wire only after Member 1 approves the documented request/response proposal. Existing
M5 does not yet implement hosted generation; the adapter remains disabled by default.
"""

from urllib.parse import urlparse

import httpx

from services.scorer.core import Generation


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
                    "max_output_tokens": 512,
                },
            )
            response.raise_for_status()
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
            raise RuntimeError("M5 hosted fallback failed") from None
