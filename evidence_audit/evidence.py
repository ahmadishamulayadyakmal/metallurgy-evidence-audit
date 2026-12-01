"""Text parsers for DOI, URL, unit-bearing claims and local file references.

Everything here is deliberately conservative. A marker that is ambiguous gets
UNVERIFIED rather than PASS, because a decision memo must not overstate which
numbers were actually reproduced.
"""

from __future__ import annotations

import re
from typing import Iterable

from .model import Claim, EXTERNAL, REPRODUCED, UNVERIFIED_CLAIM

# Engineering units that are unambiguous in this portfolio. Single-letter and
# ambiguous units (K, s, t, at. fractions without wt/at prefix) are excluded so
# prose such as "the K value" cannot become a fake numeric claim.
_UNITS = r"wt%|at%|vol%|MPa|GPa|°C|cycles|mm|μm|kg|HV|%"
CLAIM_RE = re.compile(rf"(?<![\w.])\d+(?:[.,]\d+)?\s*(?:{_UNITS})(?![\w])")

DOI_RE = re.compile(r"\b10\.\d{4,9}/\S+", re.IGNORECASE)
URL_RE = re.compile(r"https?://[^\s<>\"']+", re.IGNORECASE)

# Trailing punctuation that commonly wraps a DOI or URL in Markdown.
_TRAILING = ".,;:!)]}>"

_LOCAL_MARKERS = (
    "checksum",
    "sha256",
    "sha-256",
    "computed locally",
    "generated locally",
    "reproduced",
    "reproduction run",
    "artefact",
    "artifact",
    "results/",
    "outputs/",
    "out/",
)
_EXTERNAL_MARKERS = (
    "doi.org",
    "doi:",
    "external literature",
    "paper reports",
    "literature",
    "published",
    "quoted",
    "http://",
    "https://",
)

_FILE_EXTENSIONS = {
    ".md", ".json", ".csv", ".txt", ".dat", ".yml", ".yaml", ".bib",
    ".py", ".f90", ".ipynb", ".png", ".svg", ".h5", ".txt",
}
_INLINE_CODE_RE = re.compile(r"`([^`\n]+)`")


def _trim(value: str) -> str:
    return value.rstrip(_TRAILING)


def extract_dois(text: str) -> list[str]:
    """Return de-duplicated DOI strings in first-seen order."""
    found: list[str] = []
    for match in DOI_RE.finditer(text):
        doi = _trim(match.group(0))
        if doi and doi.lower() not in {d.lower() for d in found}:
            found.append(doi)
    return found


def extract_urls(text: str) -> list[str]:
    """Return de-duplicated http(s) URLs in first-seen order."""
    found: list[str] = []
    for match in URL_RE.finditer(text):
        url = _trim(match.group(0))
        if url and url not in found:
            found.append(url)
    return found


def _segments(text: str) -> Iterable[str]:
    """Split text into claim contexts: lines, table cells and sentences."""
    for line in text.splitlines():
        for cell in line.split("|"):
            for part in re.split(r"(?<=[.!?])\s+", cell):
                if part.strip():
                    yield part


def classify_context(context: str) -> tuple[str, str]:
    """Classify a claim from the markers in its immediate text segment.

    Mixed local and external markers are UNVERIFIED: the sentence does not say
    which number belongs to which provenance class.
    """
    low = context.lower()
    local = [m for m in _LOCAL_MARKERS if m in low]
    external = [m for m in _EXTERNAL_MARKERS if m in low]
    if local and external:
        return UNVERIFIED_CLAIM, "mixed local and external markers"
    if local:
        return REPRODUCED, "local marker: " + local[0]
    if external:
        return EXTERNAL, "external marker: " + external[0]
    return UNVERIFIED_CLAIM, "no provenance marker in claim context"


def extract_claims(repo: str, source: str, text: str) -> list:
    """Find unit-bearing numeric claims and assign a provenance class.

    The unit regex is intentionally narrow; see ``CLAIM_RE``. Source is the
    relative file name so each claim can be traced back to a line of text.
    """
    claims: list[Claim] = []
    for segment in _segments(text):
        for match in CLAIM_RE.finditer(segment):
            value = match.group(0).strip()
            unit_match = re.search(rf"(?:{_UNITS})$", value)
            unit = unit_match.group(0) if unit_match else "unknown"
            classification, evidence = classify_context(segment)
            claims.append(
                Claim(repo, source, value, unit, classification, evidence)
            )
    return claims


def normalize_file_ref(ref: str) -> str:
    """Strip common Markdown decorations from an inline-code file reference."""
    value = ref.strip().strip("`")
    if "://" in value or value.startswith("-") or " " in value:
        return ""
    if DOI_RE.search(value) or value.startswith("10."):
        return ""
    # Drop a leading Markdown image/link prefix, if present.
    value = re.sub(r"^!?\[[^\]]*]\(", "", value).rstrip(")")
    dot = value.rfind(".")
    if dot <= 0:
        return ""
    if value[dot:].lower() not in _FILE_EXTENSIONS:
        return ""
    if len(value) > 160:
        return ""
    return value


def extract_file_refs(text: str) -> list[str]:
    """Return de-duplicated, plausible local file paths from inline code."""
    refs: list[str] = []
    for match in _INLINE_CODE_RE.finditer(text):
        ref = normalize_file_ref(match.group(1))
        if ref and ref not in refs:
            refs.append(ref)
    return refs
