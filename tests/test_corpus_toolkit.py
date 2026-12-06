"""Tests for darnit-testing-poc shared corpus toolkit and coupling audit."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from darnit_testing_poc import (
    CorpusError,
    CorpusReport,
    KnownFalsePass,
    Violation,
    assert_corpus_passes,
    corpus_version,
    framework_from_toml,
    gate,
    load_fixture,
    scan_core,
    write_stand_in_tool,
)

REPO_ROOT = Path(__file__).resolve().parent.parent
SAMPLE_TOML = REPO_ROOT / "examples" / "sample-plugin" / "sample_plugin.toml"
SAMPLE_CORPUS = REPO_ROOT / "examples" / "sample-plugin" / "corpus"


def test_sample_plugin_corpus_passes() -> None:
    framework = framework_from_toml(SAMPLE_TOML)
    report = assert_corpus_passes(framework, SAMPLE_CORPUS)
    assert len(report.fixtures) == 3
    assert not report.violations


def test_false_pass_is_caught_when_existence_check_is_overly_permissive(tmp_path: Path) -> None:
    bad_toml = tmp_path / "bad.toml"
    bad_toml.write_text(
        """
[metadata]
name = "bad-plugin"
display_name = "Bad Plugin"
version = "0.1.0"
spec_version = "0.1"

[controls."SMP-01.02"]
name = "ReadmeDocumented"
description = "Checks README"
tags = { level = 1, domain = "SMP" }

[[controls."SMP-01.02".passes]]
handler = "file_exists"
files = ["README.md"]
existence = true
""",
        encoding="utf-8",
    )
    framework = framework_from_toml(bad_toml)
    with pytest.raises(AssertionError, match="false PASS on the corpus"):
        assert_corpus_passes(framework, SAMPLE_CORPUS)


def test_gate_tracks_known_and_stale_entries() -> None:
    v1 = Violation("demo", "placeholder-docs", "DEMO-01", 0, "file_exists", "NOT_PASS", "TODO only")
    known_current = KnownFalsePass("demo", "placeholder-docs", "DEMO-01", 0, "file_exists", "t1", "tracked")
    known_stale = KnownFalsePass("demo", "empty", "DEMO-02", 0, "regex", "t2", "already fixed")
    report = CorpusReport("sha256:test", ["demo"], {}, [], [], [], [v1], [])

    unexpected, stale = gate(report, [known_current, known_stale])
    assert unexpected == []
    assert stale == [known_stale]


def test_invalid_labels_rejected(tmp_path: Path) -> None:
    fx = tmp_path / "bad-fixture"
    fx.mkdir()
    (fx / "labels.toml").write_text('[fixture]\ndescription = "bad"\n[labels."X-01"]\nexpected = "MAYBE"\nwhy = "x"\n', encoding="utf-8")
    with pytest.raises(CorpusError, match="expected must be one of"):
        load_fixture(fx)


def test_corpus_version_changes_on_file_edit(tmp_path: Path) -> None:
    fx = tmp_path / "fx"
    fx.mkdir()
    (fx / "labels.toml").write_text('[fixture]\ndescription = "v1"\n', encoding="utf-8")
    v1 = corpus_version(tmp_path)
    (fx / "labels.toml").write_text('[fixture]\ndescription = "v2"\n', encoding="utf-8")
    v2 = corpus_version(tmp_path)
    assert v1 != v2


def test_stand_in_tool_runs_cross_platform(tmp_path: Path) -> None:
    tool = write_stand_in_tool(tmp_path, "mocktool", stdout="ok\n", exit_code=0)
    res = subprocess.run([str(tool)], capture_output=True, text=True, timeout=15, check=False)
    assert res.returncode == 0
    assert res.stdout.strip() == "ok"


def test_coupling_audit_finds_baseline_references(tmp_path: Path) -> None:
    (tmp_path / "clean.py").write_text("x = 1\n", encoding="utf-8")
    (tmp_path / "coupled.py").write_text('DEFAULT = "openssf-baseline"\n', encoding="utf-8")
    findings = scan_core(tmp_path)
    assert list(findings.keys()) == ["coupled.py"]
    assert findings["coupled.py"][0][0] == 1
