# Documentation index

- `README.md` — case overview, data policy, method, measured results and limitations.
- `CONTRIBUTING.md` — contribution flow and evidence standard.
- `docs/audit_method.md` — label definitions, provenance rules, worked example and known limits.
- `docs/model_card.md` — model card template for trained models.
- `docs/vv_template.md` — verification and validation report template.
- `.github/workflows/ci.yml` — runs README checks, pytest and the fixture audit on every push/PR.
- `results/scorecard.json` and `results/scorecard.csv` — generated evidence scorecard.

Case-specific results and reproduction notes are in `README.md` and in
`docs/results.md` or `docs/reproducibility_audit.md` where present. Generated
scorecards for the real portfolio can be written there with
`python -m evidence_audit --cases-root ../ --out results`.
