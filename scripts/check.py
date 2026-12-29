"""Run every local check. Usage: uv run python scripts/check.py [--skip-audit]"""

import argparse
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

CHECKS = [
    ["ruff", "check", "."],
    ["ruff", "format", "--check", "."],
    ["mypy", "src", "tests", "app.py"],
    ["sqlfluff", "lint", "src"],
    ["pytest", "--cov=gsc", "--cov-branch"],
    ["gsc.warehouse"],
]
# Needs network access. The ignored advisory is explained in SECURITY.md.
AUDIT = ["pip_audit", "--ignore-vuln", "CVE-2026-137940"]


def main() -> int:
    """Run all checks, even after a failure, and return 1 if any failed."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--skip-audit", action="store_true", help="skip the dependency audit")
    checks = CHECKS if parser.parse_args().skip_audit else [*CHECKS, AUDIT]
    failed = []
    for check in checks:
        name = " ".join(check)
        print(f"\n== {name}", flush=True)
        # sys.executable -m avoids the .exe launchers that some Windows policies block.
        if subprocess.run([sys.executable, "-m", *check], cwd=ROOT).returncode:  # noqa: S603
            failed.append(name)
    print(f"\nFailed: {', '.join(failed)}" if failed else "\nAll checks passed.")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
