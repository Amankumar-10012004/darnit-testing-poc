"""Cross-platform stand-in executable helpers for offline plugin testing."""

from __future__ import annotations

import os
import sys
from pathlib import Path


def write_stand_in_tool(
    bin_dir: Path,
    name: str,
    *,
    stdout: str = "",
    exit_code: int = 0,
    script: str = "",
) -> Path:
    """Write an executable ``bin_dir/name`` standing in for a real CLI tool.

    Writes a POSIX shell script ``bin_dir/<name>``, and on Windows also creates a
    ``.cmd`` + Python shim so ``subprocess.run([name, ...])`` works without POSIX
    shebang execution support.
    """
    lines = ["#!/bin/sh", script]
    if stdout:
        output = bin_dir / f"{name}.stdout"
        output.write_text(stdout, encoding="utf-8")
        lines.append(f"cat '{output}'")
    lines.append(f"exit {exit_code}")
    tool = bin_dir / name
    tool.write_text("\n".join(lines) + "\n", encoding="utf-8")
    tool.chmod(0o755)

    if os.name == "nt":
        py_path = bin_dir / f"_{name}_shim.py"
        py_path.write_text(
            "import sys\n"
            + (f"sys.stdout.write({stdout!r})\n" if stdout else "")
            + f"sys.exit({exit_code})\n",
            encoding="utf-8",
        )
        cmd_path = bin_dir / f"{name}.cmd"
        cmd_path.write_text(
            f'@echo off\n"{sys.executable}" "{py_path}" %*\n',
            encoding="utf-8",
        )
        return cmd_path
    return tool
