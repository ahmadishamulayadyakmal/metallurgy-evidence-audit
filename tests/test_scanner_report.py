"""Integration tests: tri-state scorecard and report data integrity."""

import csv
import json
from pathlib import Path

from evidence_audit.model import FAIL, PASS, UNVERIFIED
from evidence_audit.report import build_document, write_csv, write_json
from evidence_audit.scanner import discover_repos, scan_repo

FIXTURES = Path(__file__).parent / "fixtures" / "cases"


def _statuses(score):
    return {check.check: check.status for check in score.checks}


def test_fixtures_cover_all_three_labels():
    scores = {s.repo: s for s in (scan_repo(p) for p in discover_repos(FIXTURES))}
    assert set(scores) == {
        "case_alpha_evidenced", "case_beta_unlabelled",
        "case_delta_qualitative", "case_gamma_missing",
    }

    alpha = _statuses(scores["case_alpha_evidenced"])
    assert alpha["readme_present"] == PASS
    assert alpha["evidence_sections"] == PASS
    assert alpha["doi_present"] == PASS
    assert alpha["referenced_files_exist"] == PASS
    assert alpha["claim_provenance"] == PASS
    assert alpha["doi_registration"] == UNVERIFIED  # offline by default

    beta = _statuses(scores["case_beta_unlabelled"])
    assert beta["claim_provenance"] == FAIL
    assert beta["doi_present"] == PASS

    gamma = _statuses(scores["case_gamma_missing"])
    assert gamma["evidence_sections"] == FAIL
    assert gamma["doi_present"] == FAIL
    assert gamma["referenced_files_exist"] == FAIL
    assert gamma["claim_provenance"] == FAIL

    delta = _statuses(scores["case_delta_qualitative"])
    assert delta["referenced_files_exist"] == UNVERIFIED
    assert delta["claim_provenance"] == UNVERIFIED
    assert delta["url_present"] == PASS

    # Every check must carry one of exactly three labels.
    for score in scores.values():
        for check in score.checks:
            assert check.status in (PASS, FAIL, UNVERIFIED)
            assert check.detail


def test_doi_link_alone_is_not_data_provenance_url(tmp_path):
    repo = tmp_path / "doi_only"
    repo.mkdir()
    (repo / "README.md").write_text(
        "# DOI only\n\n## Journal references\n\n"
        "- [DOI](https://doi.org/10.1186/2193-9772-3-8)\n",
        encoding="utf-8",
    )
    statuses = _statuses(scan_repo(repo))
    assert statuses["doi_present"] == PASS
    assert statuses["url_present"] == FAIL  # a literature DOI is not a data/code URL


def test_readme_presence_ignores_document_size_limit(tmp_path):
    repo = tmp_path / "large_readme"
    repo.mkdir()
    (repo / "README.md").write_text("# Big\n" + ("x" * 201_000), encoding="utf-8")
    assert _statuses(scan_repo(repo))["readme_present"] == PASS


def test_offline_never_emits_pass_for_network_check():
    scores = [scan_repo(p) for p in discover_repos(FIXTURES)]
    network_checks = [
        check for score in scores for check in score.checks
        if check.check.startswith("doi_registration")
    ]
    assert network_checks
    assert all(check.status == UNVERIFIED for check in network_checks)


def test_json_and_csv_scorecards_have_consistent_tallies(tmp_path):
    scores = [scan_repo(p) for p in discover_repos(FIXTURES)]
    document = build_document(scores, network=False, cases_root=str(FIXTURES))
    write_json(document, tmp_path / "scorecard.json")
    write_csv(scores, tmp_path / "scorecard.csv")

    loaded = json.loads((tmp_path / "scorecard.json").read_text(encoding="utf-8"))
    summary = loaded["summary"]
    expected_checks = sum(len(score.checks) for score in scores)
    assert summary["repos_scanned"] == len(scores)
    assert summary["checks_total"] == expected_checks
    assert sum(summary["checks"].values()) == expected_checks
    assert summary["network_enabled"] is False
    assert 0.0 <= summary["check_pass_pct"] <= 100.0

    for case in loaded["cases"]:
        assert sum(case["tally"].values()) == len(case["checks"])
        assert sum(case["claim_tally"].values()) == len(case["claims"])

    with (tmp_path / "scorecard.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == expected_checks
    assert {row["status"] for row in rows} <= {PASS, FAIL, UNVERIFIED}
    assert {row["repo"] for row in rows} == {score.repo for score in scores}
