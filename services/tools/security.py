"""Narrow API destinations, DNS-pinned TLS and untrusted-content normalization."""

from __future__ import annotations

import html
import http.client
import ipaddress
import json
import re
import socket
import ssl
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urljoin, urlsplit

from services.common.http import ServiceError

HOSTS = {"hacker-news.firebaseio.com", "api.github.com", "api.producthunt.com", "generativelanguage.googleapis.com", "api.groq.com"}
PATHS = {
    "api.groq.com": r"^/openai/v1/(chat/completions|models)$",
    "hacker-news.firebaseio.com": r"^/(robots\.txt|v0/(showstories\.json|item/[1-9][0-9]{0,11}\.json))$",
    "api.github.com": r"^/(robots\.txt|search/repositories)$",
    "api.producthunt.com": r"^/(robots\.txt|v2/api/graphql)$",
    "generativelanguage.googleapis.com": r"^/v1beta/models/gemini-[A-Za-z0-9._-]+:generateContent$",
}
INSTRUCTIONS = re.compile(
    r"(?i)(ignore\s+(all\s+)?(previous|prior|above)\s+instructions|"
    r"(system|developer)\s*(prompt|message)\s*:|"
    r"you\s+are\s+(now\s+)?(chatgpt|an?\s+(ai|assistant))|"
    r"reveal\s+.{0,30}(secret|token|password)|"
    r"<\|(?:system|im_start|assistant)|\[INST\]|"
    r"execute\s+(this|the following)\s+(command|code))"
)


def validate_url(url: str) -> tuple[str, str]:
    try:
        parsed = urlsplit(url)
        host = parsed.hostname or ""
        if (
            parsed.scheme != "https"
            or host not in HOSTS
            or parsed.port not in (None, 443)
            or parsed.username
            or parsed.password
            or parsed.fragment
            or "\\" in url
            or not re.fullmatch(PATHS[host], parsed.path)
            or len(url) > 4096
        ):
            raise ValueError
        return host, parsed.path + ("?" + parsed.query if parsed.query else "")
    except (ValueError, KeyError):
        raise ServiceError(
            403, "source_not_allowed", "Only configured official API endpoints are allowed"
        ) from None


def public_addresses(host: str) -> list[str]:
    records = socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM)
    addresses = sorted(
        {str(item[4][0]) for item in records},
        key=lambda value: (ipaddress.ip_address(value).version != 4, value),
    )
    if not addresses or any(not ipaddress.ip_address(address).is_global for address in addresses):
        raise ServiceError(403, "unsafe_dns", "Source DNS resolved to a non-public address")
    return addresses


class PinnedTLS(http.client.HTTPSConnection):
    def __init__(self, host: str, address: str):
        super().__init__(host, timeout=10)
        self.address = address

    def connect(self) -> None:
        # Connect to the address already validated, retaining certificate/SNI hostname checks.
        sock = socket.create_connection((self.address, 443), timeout=self.timeout)
        self.sock = ssl.create_default_context().wrap_socket(sock, server_hostname=self.host)


def request(
    url: str, headers: dict[str, str], body: bytes | None = None, max_bytes: int = 3_000_000
) -> tuple[int, dict[str, str], bytes]:
    for hop in range(3):
        host, path = validate_url(url)
        addresses = public_addresses(host)
        connection = PinnedTLS(host, addresses[0])
        try:
            connection.request(
                "POST" if body is not None else "GET",
                path,
                body=body,
                headers=headers | {"Accept-Encoding": "identity"},
            )
            response = connection.getresponse()
            metadata = {key.lower(): value for key, value in response.getheaders()}
            status = response.status
            if status in {301, 302, 303, 307, 308}:
                destination = urljoin(url, metadata.get("location", ""))
                next_host, _ = validate_url(destination)
                if (
                    next_host != host
                    or body is not None
                    or hop == 2
                    or not metadata.get("location")
                ):
                    raise ServiceError(
                        403, "unsafe_redirect", "Unsafe or excessive source redirect blocked"
                    )
                url = destination
                continue
            if metadata.get("content-encoding", "identity").lower() != "identity":
                raise ServiceError(502, "compressed_source", "Unexpected encoded source response")
            try:
                declared_length=int(metadata.get('content-length','0'))
            except ValueError:
                raise ServiceError(502,'invalid_source_headers','Source sent an invalid content length',True) from None
            if declared_length > max_bytes:
                raise ServiceError(502, "source_too_large", "Source response exceeds allowed size")
            data = response.read(max_bytes + 1)
            if len(data) > max_bytes:
                raise ServiceError(502, "source_too_large", "Source response exceeds allowed size")
            return status, metadata, data
        except http.client.HTTPException:
            raise ServiceError(502,'source_transport_error','Source HTTP transport failed',True) from None
        finally:
            connection.close()
    raise ServiceError(403, "unsafe_redirect", "Source redirect limit exceeded")


class PlainText(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.parts: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"script", "style", "iframe"}:
            self.hidden += 1
        elif tag in {"p", "br", "li", "div"}:
            self.parts.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if tag in {"script", "style", "iframe"}:
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def clean_text(text: str) -> tuple[str, bool]:
    parser = PlainText()
    parser.feed(text[:200_000])
    text = html.unescape("".join(parser.parts))
    poisoned = bool(INSTRUCTIONS.search(text))
    if poisoned:
        # Quarantine the complete field rather than retaining a nearby instruction fragment.
        return "[Source field quarantined: model-directed instructions]", True
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    return re.sub(r"\s+", " ", text).strip(), False


def sanitize(value: Any) -> tuple[Any, int]:
    if isinstance(value, str):
        text, flagged = clean_text(value)
        return text, int(flagged)
    if isinstance(value, list):
        items = [sanitize(item) for item in value]
        return [item[0] for item in items], sum(item[1] for item in items)
    if isinstance(value, dict):
        fields = {
            key: sanitize(item)
            for key, item in value.items()
            if key not in {"email", "owner", "by", "makers", "user", "users"}
        }
        return {key: item[0] for key, item in fields.items()}, sum(
            item[1] for item in fields.values()
        )
    return value, 0


def json_body(data: bytes) -> Any:
    if not data.strip():
        raise ServiceError(502, "empty_source", "Source returned an empty response", True)
    try:
        return json.loads(data)
    except (ValueError, UnicodeError):
        raise ServiceError(
            502, "invalid_source_json", "Source did not return valid JSON", True
        ) from None
