"""CLI entry point for the Darnit Shared Testing Toolkit POC."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from darnit_testing_poc.corpus import (
    CorpusReport,
    fixture_dirs,
    framework_from_toml,
    gate,
    load_framework,
    load_known_false_pass,
    run_corpus,
)
from darnit_testing_poc.coupling_audit import format_coupling_report, scan_core


def _format_text(report: CorpusReport, unexpected_count: int, stale_count: int) -> str:
    lines = [
        "Darnit Shared Plugin Testing Toolkit (POC)",
        f"Framework      : {', '.join(report.frameworks)}",
        f"Corpus Version : {report.corpus_version[:19]}...",
        f"Fixtures       : {len(report.fixtures)}",
        f"Controls Tested: {len(report.controls)}",
        f"False PASSes   : {unexpected_count}",
        f"Stale Known    : {stale_count}",
        "",
        "Fixture Outcomes:",
    ]
    for outcome in report.controls:
        lines.append(
            f"  - [{outcome.verdict.upper():12s}] {outcome.fixture:22s} "
            f"{outcome.control_id:12s} expected={outcome.expected:8s} actual={outcome.status}"
        )
    if report.violations:
        lines.append("")
        lines.append("Violations:")
        for violation in report.violations:
            lines.append(f"  * {violation.describe()}")
    return "\n".join(lines)


def _cmd_corpus(args: argparse.Namespace) -> int:
    corpus_root = args.corpus.resolve()
    if not corpus_root.is_dir():
        print(f"Error: corpus directory not found: {corpus_root}", file=sys.stderr)
        return 2

    framework = framework_from_toml(args.toml.resolve()) if args.toml else load_framework(args.framework)
    report = run_corpus(framework, corpus_root)
    known = load_known_false_pass(args.known_false_pass) if args.known_false_pass else []
    unexpected, stale = gate(report, known)
    measured = {c.fixture for c in report.controls}
    missing = sorted(p.name for p in fixture_dirs(corpus_root) if p.name not in measured)

    if args.format == "json":
        payload = report.to_dict()
        payload["unexpected_violations"] = [v.describe() for v in unexpected]
        payload["stale_known"] = [k.control_id for k in stale]
        payload["unmeasured_fixtures"] = missing
        print(json.dumps(payload, indent=2))
    else:
        print(_format_text(report, len(unexpected), len(stale)))
        if missing:
            print(f"\nUnmeasured fixtures: {missing}")
        if report.unknown_labels:
            print(f"\nUnknown control labels: {report.unknown_labels}")

    ok = not unexpected and not stale and not missing and not report.unknown_labels
    return 0 if ok else 1


def _cmd_audit_coupling(args: argparse.Namespace) -> int:
    findings = scan_core(args.core_path.resolve())
    print(format_coupling_report(findings))
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Darnit Shared Plugin Testing Toolkit POC")
    subparsers = parser.add_subparsers(dest="command", required=True)

    corpus_p = subparsers.add_parser("corpus", help="Run adversarial corpus gate for a plugin")
    group = corpus_p.add_mutually_exclusive_group(required=True)
    group.add_argument("--framework", help="Installed plugin name (e.g., hello, community-spec, amber)")
    group.add_argument("--toml", type=Path, help="Path to standalone framework .toml file")
    corpus_p.add_argument("--corpus", required=True, type=Path, help="Directory of labelled fixture folders")
    corpus_p.add_argument("--known-false-pass", type=Path, default=None, help="Optional known_false_pass.toml")
    corpus_p.add_argument("--format", choices=("text", "json"), default="text", help="Output format")

    audit_p = subparsers.add_parser("audit-coupling", help="Scan Darnit core for Baseline references")
    audit_p.add_argument("--core-path", required=True, type=Path, help="Path to packages/darnit/src/darnit")

    args = parser.parse_args(argv)
    if args.command == "corpus":
        return _cmd_corpus(args)
    return _cmd_audit_coupling(args)


if __name__ == "__main__":
    raise SystemExit(main())
