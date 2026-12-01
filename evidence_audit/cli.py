"""Command-line entry point for the evidence auditor."""

from __future__ import annotations

import argparse
from pathlib import Path

from . import __version__
from .report import build_document, format_console, write_csv, write_json
from .scanner import discover_repos, scan_repo


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="evidence-audit",
        description="Scan case repositories and emit a PASS/FAIL/UNVERIFIED scorecard.",
    )
    parser.add_argument(
        "--cases-root", default="tests/fixtures/cases", type=Path,
        help="directory containing case repositories (default: bundled synthetic fixtures)",
    )
    parser.add_argument(
        "--out", default="results", type=Path,
        help="output directory for scorecard.json and scorecard.csv",
    )
    parser.add_argument(
        "--network", action="store_true",
        help="enable opt-in DOI registration lookups (default: offline, UNVERIFIED)",
    )
    parser.add_argument(
        "--timeout", type=float, default=3.0,
        help="per-request network timeout in seconds (default: 3.0)",
    )
    parser.add_argument(
        "--max-dois", type=int, default=3,
        help="maximum DOIs checked per repository (default: 3)",
    )
    parser.add_argument("--version", action="version", version=f"evidence-audit {__version__}")
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.timeout <= 0:
        raise SystemExit("--timeout must be positive")
    if args.max_dois < 1:
        raise SystemExit("--max-dois must be >= 1")

    repos = discover_repos(args.cases_root)
    scores = [
        scan_repo(repo, network=args.network, timeout=args.timeout, max_dois=args.max_dois)
        for repo in repos
    ]
    document = build_document(
        scores, network=args.network, cases_root=str(args.cases_root)
    )
    write_json(document, args.out / "scorecard.json")
    write_csv(scores, args.out / "scorecard.csv")
    print(format_console(scores, document["summary"]))
    print(f"Wrote {args.out / 'scorecard.json'} and {args.out / 'scorecard.csv'}")
    return 0
