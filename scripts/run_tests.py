"""Runs full pytest suite across unit, failure-injection, and end-to-end tests."""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    evidence_dir = ROOT / "reports" / "evidence"
    evidence_dir.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pytest", "tests/", "failure_tests/", "-v", "--tb=short"]
    proc = subprocess.run(cmd, cwd=str(ROOT), capture_output=True, text=True)
    print(proc.stdout)
    if proc.stderr:
        print(proc.stderr)
    (evidence_dir / "pytest_results.txt").write_text(proc.stdout + "\n" + proc.stderr, encoding="utf-8")
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())
