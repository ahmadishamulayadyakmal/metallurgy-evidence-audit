"""Opt-in, time-limited DOI registration checks.

Network use is never implied. Callers pass ``enabled=False`` to get UNVERIFIED
labels without a single socket being opened.
"""

from __future__ import annotations

from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen

from .model import FAIL, PASS, UNVERIFIED

_USER_AGENT = "metallurgy-evidence-audit/0.1 (evidence provenance check)"
_RESOLVERS = (
    ("Crossref", "https://api.crossref.org/works/"),
    ("DataCite", "https://api.datacite.org/dois/"),
)


def resolve_doi(doi: str, timeout: float = 3.0) -> tuple[str, str]:
    """Look up a DOI in public registration agencies.

    Returns (PASS|FAIL|UNVERIFIED, detail). A timeout or transport failure is
    UNVERIFIED rather than FAIL: absence of network is not evidence of a bad
    DOI. A 404 from *both* registries is a FAIL.
    """
    errors: list[str] = []
    for agency, base in _RESOLVERS:
        url = base + quote(doi, safe="")
        request = Request(url, headers={"User-Agent": _USER_AGENT})
        try:
            with urlopen(request, timeout=timeout) as response:
                status = getattr(response, "status", 200)
                return PASS, f"{agency} HTTP {status}"
        except HTTPError as exc:
            if exc.code == 404:
                errors.append(f"{agency} HTTP 404")
                continue
            errors.append(f"{agency} HTTP {exc.code}")
        except (URLError, TimeoutError, OSError) as exc:
            errors.append(f"{agency} {type(exc).__name__}")
    if errors and all("HTTP 404" in message for message in errors):
        return FAIL, "; ".join(errors)
    return UNVERIFIED, "; ".join(errors) or "no resolver answered"
