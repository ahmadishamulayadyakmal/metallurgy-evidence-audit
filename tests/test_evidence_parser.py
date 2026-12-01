"""Parser tests: provenance classification must not overstate a claim."""

from evidence_audit.evidence import (
    extract_claims,
    extract_dois,
    extract_file_refs,
    extract_urls,
    normalize_file_ref,
)
from evidence_audit.model import EXTERNAL, REPRODUCED, UNVERIFIED_CLAIM


def test_claim_provenance_classes_are_distinct():
    text = (
        "Stefan front-position error 0.8% computed locally from `results/metrics.json`.\n"
        "Published fatigue-strength reduction 18% is external literature (DOI below).\n"
        "Measured shell growth 3.2 mm with no provenance statement.\n"
        "Reported 4.1 wt% and 2.0 wt% chromium are external literature but recomputed locally.\n"
    )
    claims = extract_claims("demo", "README.md", text)
    by_text = {claim.text: claim for claim in claims}

    assert by_text["0.8%"].classification == REPRODUCED
    assert by_text["18%"].classification == EXTERNAL
    assert by_text["3.2 mm"].classification == UNVERIFIED_CLAIM
    # Mixed local + external markers in one context must not be counted as
    # reproduced: the sentence does not say which number belongs where.
    mixed = [c for c in claims if c.text in {"4.1 wt%", "2.0 wt%"}]
    assert mixed and all(c.classification == UNVERIFIED_CLAIM for c in mixed)
    assert all(c.unit for c in claims)


def test_unit_regex_ignores_bare_numbers_and_ambiguous_letters():
    text = "Eleven cases, version v1.0.0, K factor 3, 250 cycles, 5 wt% Cr."
    claims = extract_claims("demo", "README.md", text)
    assert {c.text for c in claims} == {"250 cycles", "5 wt%"}


def test_doi_url_and_file_ref_extraction_strips_markdown_noise():
    text = (
        "- **R07** ([DOI](https://doi.org/10.1016/j.commatsci.2018.05.018)).\n"
        "- Data: https://example.org/open-data,\n"
        "- Artefacts: `results/metrics.json`, `docs/index.md`, `fpm test`, `v1.0.0`.\n"
    )
    assert extract_dois(text) == ["10.1016/j.commatsci.2018.05.018"]
    assert "https://example.org/open-data" in extract_urls(text)
    assert extract_file_refs(text) == ["results/metrics.json", "docs/index.md"]
    assert normalize_file_ref("https://example.org/a.json") == ""
