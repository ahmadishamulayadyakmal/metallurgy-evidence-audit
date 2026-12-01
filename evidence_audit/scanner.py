"""Repository discovery and the seven evidence checks applied to each repo."""

from __future__ import annotations

import re
from pathlib import Path

from . import evidence
from .model import FAIL, PASS, UNVERIFIED, CaseScore
from .network import resolve_doi

# Only small prose artefacts are read. Generated data and publisher PDFs are
# deliberately out of scope and are never opened.
AUDITED_DOCS = (
    "README.md",
    "docs/results.md",
    "docs/reproducibility_audit.md",
    "results/README.md",
)
MAX_DOC_BYTES = 200_000
EXCLUDED_DIRS = {
    ".git", ".venv", "venv", "__pycache__", "node_modules", ".pytest_cache",
    "results", "site-packages",
}

_SECTION_GROUPS = {
    "problem": ("industrial problem", "problem"),
    "method": ("tool chain", "method", "methods"),
    "results": ("validation & claims", "validation and claims", "results"),
    "limits": ("limitations", "limits"),
}


def discover_repos(root: Path) -> list[Path]:
    """Return immediate child directories that look like case repositories."""
    root = Path(root)
    if not root.is_dir():
        raise NotADirectoryError(f"cases root is not a directory: {root}")
    repos: list[Path] = []
    for child in sorted(root.iterdir(), key=lambda p: p.name.lower()):
        if not child.is_dir() or child.name in EXCLUDED_DIRS or child.name.startswith("."):
            continue
        markers = ("README.md", ".git", "pyproject.toml", "docs", "src", "tests")
        if any((child / marker).exists() for marker in markers):
            repos.append(child)
    return repos


def read_sources(repo: Path) -> list[tuple[str, str]]:
    """Read the small prose artefacts of one repo as (relative path, text)."""
    sources: list[tuple[str, str]] = []
    for rel in AUDITED_DOCS:
        path = repo / rel
        if not path.is_file():
            continue
        if path.stat().st_size > MAX_DOC_BYTES:
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        sources.append((rel, text))
    return sources


def _section_check(score: CaseScore, sources: list[tuple[str, str]]) -> None:
    if not sources:
        score.add("evidence_sections", UNVERIFIED, "no audited prose source found")
        return
    headings = set()
    for _, text in sources:
        for match in re.finditer(r"(?m)^#{1,6}\s+(.+?)\s*$", text):
            headings.add(match.group(1).strip().lower().rstrip(":"))
    missing = [
        name for name, alternatives in _SECTION_GROUPS.items()
        if not any(alt in headings for alt in alternatives)
    ]
    if missing:
        score.add("evidence_sections", FAIL, "missing: " + ", ".join(sorted(missing)))
    else:
        score.add("evidence_sections", PASS, "problem/method/results/limits sections present")


def _is_provenance_url(url: str) -> bool:
    """A DOI resolver link is literature, not a data/code provenance URL."""
    host = url.split("//", 1)[-1].split("/", 1)[0].lower()
    return host not in {"doi.org", "dx.doi.org", "www.doi.org"}


def _presence_check(score: CaseScore, name: str, values: list[str], unit: str) -> None:
    if values:
        score.add(name, PASS, f"{len(values)} {unit} found")
    else:
        score.add(name, FAIL, f"no {unit} found in audited sources")


def _file_ref_check(score: CaseScore, sources: list[tuple[str, str]], repo: Path) -> None:
    refs: list[str] = []
    for _, text in sources:
        for ref in evidence.extract_file_refs(text):
            if ref not in refs:
                refs.append(ref)
    if not refs:
        score.add("referenced_files_exist", UNVERIFIED, "no inline-code file references found")
        return
    missing = [ref for ref in refs if not (repo / ref).is_file()]
    if missing:
        score.add(
            "referenced_files_exist", FAIL,
            f"{len(missing)}/{len(refs)} missing: " + ", ".join(missing[:5]),
        )
    else:
        score.add("referenced_files_exist", PASS, f"all {len(refs)} referenced files exist")


def _claim_check(score: CaseScore) -> None:
    if not score.claims:
        score.add("claim_provenance", UNVERIFIED, "no unit-bearing numeric claims found")
        return
    tally = score.claim_tally()
    if tally["UNVERIFIED"]:
        score.add(
            "claim_provenance", FAIL,
            f"{tally['UNVERIFIED']}/{len(score.claims)} numeric claims lack provenance",
        )
    else:
        score.add(
            "claim_provenance", PASS,
            f"all {len(score.claims)} numeric claims traceable"
            f" ({tally['REPRODUCED']} local, {tally['EXTERNAL']} external)",
        )


def _network_check(
    score: CaseScore, dois: list[str], enabled: bool, timeout: float, max_dois: int
) -> None:
    if not enabled:
        score.add("doi_registration", UNVERIFIED, "network verification disabled (offline mode)")
        return
    if not dois:
        score.add("doi_registration", UNVERIFIED, "no DOI found in audited sources")
        return
    selected = dois[:max_dois]
    results = [(doi, *resolve_doi(doi, timeout)) for doi in selected]
    for doi, status, detail in results:
        score.add(f"doi_registration[{doi}]", status, detail)
    if len(dois) > len(selected):
        score.add(
            "doi_registration_coverage", UNVERIFIED,
            f"only {len(selected)}/{len(dois)} DOIs checked (--max-dois={max_dois})",
        )


def scan_repo(
    repo: Path,
    *,
    network: bool = False,
    timeout: float = 3.0,
    max_dois: int = 3,
) -> CaseScore:
    """Scan one repository and return its labelled scorecard."""
    repo = Path(repo)
    score = CaseScore(repo.name, str(repo))
    sources = read_sources(repo)

    # Presence is a filesystem fact; the 200 kB limit applies only to parsed
    # prose, so an oversized README must not be reported as missing.
    if (repo / "README.md").is_file():
        score.add("readme_present", PASS, "README.md found")
    else:
        score.add("readme_present", FAIL, "README.md missing")

    _section_check(score, sources)

    dois: list[str] = []
    urls: list[str] = []
    for rel, text in sources:
        for doi in evidence.extract_dois(text):
            if doi not in dois:
                dois.append(doi)
        for url in evidence.extract_urls(text):
            if url not in urls:
                urls.append(url)
        for claim in evidence.extract_claims(repo.name, rel, text):
            score.claims.append(claim)

    _presence_check(score, "doi_present", dois, "DOI")
    _presence_check(
        score, "url_present", [u for u in urls if _is_provenance_url(u)],
        "data/code URL",
    )
    _file_ref_check(score, sources, repo)
    _claim_check(score)
    _network_check(score, dois, network, timeout, max_dois)
    return score
