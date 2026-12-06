"""Scan Darnit core modules for OpenSSF Baseline coupling points."""

from __future__ import annotations

import re
from pathlib import Path

BASELINE_PATTERN = re.compile(
    r"openssf-baseline|darnit-baseline|darnit_baseline|x-openssf-baseline|\.baseline\.toml|BaselineExtension",
    re.IGNORECASE,
)


def scan_core(core_root: Path) -> dict[str, list[tuple[int, str]]]:
    """Return ``{relative_path: [(line_number, line_text), ...]}`` for all Baseline matches."""
    if not core_root.is_dir():
        raise FileNotFoundError(f"Core directory not found: {core_root}")
    findings: dict[str, list[tuple[int, str]]] = {}
    for path in sorted(core_root.rglob("*")):
        if not path.is_file() or path.suffix not in (".py", ".md", ".toml"):
            continue
        rel = path.relative_to(core_root).as_posix()
        matches: list[tuple[int, str]] = []
        for lineno, line in enumerate(path.read_text(encoding="utf-8", errors="ignore").splitlines(), start=1):
            if BASELINE_PATTERN.search(line):
                matches.append((lineno, line.strip()))
        if matches:
            findings[rel] = matches
    return findings


def format_coupling_report(findings: dict[str, list[tuple[int, str]]]) -> str:
    """Format a readable summary table of Baseline-coupled modules."""
    total_hits = sum(len(v) for v in findings.values())
    lines = [
        f"Baseline Coupling Scan: {len(findings)} core modules, {total_hits} total references",
        "",
        f"{'Module':<45} {'Hits':>5}",
        "-" * 52,
    ]
    for mod, hits in findings.items():
        lines.append(f"{mod:<45} {len(hits):>5}")
    return "\n".join(lines)
