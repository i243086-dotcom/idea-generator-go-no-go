"""RFC9309 wildcard/end-anchor matching with longest-rule and Allow tie precedence.

urllib.robotparser does not implement wildcard/$ rules used by the official HN API.
Only provider API endpoint requests are possible; this does not authorize page scraping.
"""

from __future__ import annotations

import re
from urllib.parse import urlsplit


def allowed(rules: str, url: str, agent: str) -> bool:
    groups: list[tuple[list[str], list[tuple[bool, str]]]] = []
    agents: list[str] = []
    directives: list[tuple[bool, str]] = []
    for raw in rules.splitlines():
        line = raw.split("#", 1)[0].strip()
        if ":" not in line:
            continue
        key, value = (part.strip() for part in line.split(":", 1))
        key = key.lower()
        if key == "user-agent":
            if directives:
                groups.append((agents, directives))
                agents = []
                directives = []
            agents.append(value.lower())
        elif key in {"allow", "disallow"} and agents and value:
            directives.append((key == "allow", value))
    if agents:
        groups.append((agents, directives))
    specific = [
        len(token)
        for names, _ in groups
        for token in names
        if token != "*" and token in agent.lower()
    ]
    specificity = max(specific, default=0)
    selected = [
        entries
        for names, entries in groups
        if any(
            (len(token) == specificity and token in agent.lower()) if specificity else token == "*"
            for token in names
        )
    ]
    target = urlsplit(url).path or "/"
    if urlsplit(url).query:
        target += "?" + urlsplit(url).query
    matches = []
    for entries in selected:
        for permit, path in entries:
            anchor = path.endswith("$")
            expression = re.escape(path[:-1] if anchor else path).replace(r"\*", ".*")
            if re.match("^" + expression + ("$" if anchor else ""), target):
                matches.append((len(path.replace("*", "").rstrip("$").encode()), permit))
    return max(matches, default=(0, True))[1]
