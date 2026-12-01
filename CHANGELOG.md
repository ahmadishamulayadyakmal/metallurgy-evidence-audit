# Changelog

## [Unreleased]

- Added a stdlib-only cross-repository evidence auditor (`evidence_audit/`) with
  seven PASS/FAIL/UNVERIFIED checks, opt-in time-limited DOI lookups, and JSON
  and CSV scorecard writers.
- Added synthetic fixture repositories and six pytest tests covering claim
  classification, tri-state labels and scorecard data integrity.
- Updated CI to install pytest, run the test suite and regenerate the scorecard
  on every push and pull request.
- Documented the method in `docs/audit_method.md` and recorded the measured
  baseline and results in `README.md`.
