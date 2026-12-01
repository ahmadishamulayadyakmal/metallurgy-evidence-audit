# Audit method (C12)

## Question

For each case repository in the portfolio, decide which numeric claims are
locally reproduced, which are external literature with a DOI/URL, and which
cannot be classified from the committed evidence.

## Scope

The scanner opens only small prose artefacts from each repository:

- `README.md`
- `docs/results.md` (if present)
- `docs/reproducibility_audit.md` (if present)
- `results/README.md` (if present)

Files larger than 200 kB are skipped, and generated data, publisher PDFs and
hidden directories (`.venv`, `.git`, `__pycache__`) are never opened.

## Checks and labels

Every check carries exactly one label:

| Label | Meaning |
|---|---|
| `PASS` | The required evidence was found locally. |
| `FAIL` | Required evidence is absent or a referenced file does not exist. |
| `UNVERIFIED` | The check could not be decided: no applicable evidence, or network verification was off. |

The seven per-repository checks are:

1. `readme_present` — `README.md` exists.
2. `evidence_sections` — problem, method, results and limitations headings are present.
3. `doi_present` — at least one well-formed DOI string (`10.NNNN/...`).
4. `url_present` — at least one non-DOI `http(s)` URL for data/code provenance. DOI resolver links are counted by `doi_present` only, because a literature DOI is not evidence of an open data or code artefact.
5. `referenced_files_exist` — every inline-code path with a known extension in the audited prose exists on disk. `UNVERIFIED` when there are no such references.
6. `claim_provenance` — every unit-bearing numeric claim has a provenance marker in its own text segment. `UNVERIFIED` when there are no numeric claims.
7. `doi_registration` — optional DOI registration lookup, capped at `--max-dois` per repository and `--timeout` seconds per request. Without `--network` this is always `UNVERIFIED`.

## Claim classification

The unit regex is deliberately narrow: `wt%`, `at%`, `vol%`, `MPa`, `GPa`,
`°C`, `cycles`, `mm`, `μm`, `kg`, `HV` and `%`. Bare numbers and ambiguous
single letters (`K`, `s`, `t`) are excluded to avoid inventing claims.

For each matched number, markers in the same text segment decide the class:

- local markers (`checksum`, `sha256`, `computed locally`, `reproduced`, `results/`, ...) → `REPRODUCED`;
- external markers (`doi.org`, `doi:`, `external literature`, `published`, `quoted`, `http(s)`, ...) → `EXTERNAL`;
- both or neither → `UNVERIFIED`.

A mixed marker set is deliberately downgraded rather than counted as a
reproduction. A claim split across lines may also be downgraded; this is a
known false-negative source.

## Worked example (Y2R12 error-modality warning)

Agrawal et al. (2014), DOI `10.1186/2193-9772-3-8`, report an R² for fatigue
strength. If a case README quotes that number next to a DOI or the words
"external literature", the auditor labels it `EXTERNAL`. If the README instead
presents it beside a local checksum or `results/` artefact without an external
marker, the auditor labels it `REPRODUCED` — which is exactly the error modality
to catch before a decision memo is written. The R² value itself is **not**
reproduced by this repository; only the labelling rule is implemented and
tested here.

## Reproduction

```bash
python -m venv .venv
.venv/Scripts/python.exe -m pip install pytest   # Windows
python -m pytest -q
python -m evidence_audit --cases-root tests/fixtures/cases --out results
```

To audit the real sibling repositories from the portfolio root:

```bash
python -m evidence_audit --cases-root ../ --out results
```

Add `--network --timeout 3` to enable time-limited DOI registration checks.
Without it, no socket is opened and network labels are `UNVERIFIED`.

## Limits

- Marker-based classification is heuristic, not a natural-language proof. A
  carefully worded README can be misclassified; a human still signs off.
- `doi_present` checks string form, not correctness; use `--network` for a
  registration lookup, and even that does not verify the cited number.
- Existence checks confirm a path, not its checksum or content. Content-level
  verification belongs to the individual case repositories (R31 V&V).
- The committed scorecard is generated from synthetic fixtures, not from the
  live sibling repositories, so it is a method demonstration rather than a
  portfolio-wide verdict.
