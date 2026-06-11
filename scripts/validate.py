#!/usr/bin/env python3
"""Comprehensive validation script for Local CI Bridge project.

Runs all quality checks: linting, type checking, and tests.
Exits with code 1 if any check fails.
"""

import subprocess
import sys


def run(cmd: list[str], description: str) -> bool:
    print(f"\n{'=' * 60}")
    print(f"  Running: {description}")
    print(f"  Command: {' '.join(cmd)}")
    print(f"{'=' * 60}")
    result = subprocess.run(cmd)
    if result.returncode != 0:
        print(f"\n  FAILED: {description}")
        return False
    print(f"\n  PASSED: {description}")
    return True


def main() -> None:
    checks = [
        (["ruff", "check", "local_ci_bridge/", "tests/"], "Linting (ruff)"),
        (["ruff", "format", "--check", "local_ci_bridge/", "tests/"], "Format check (ruff)"),
        (["mypy", "local_ci_bridge/"], "Type checking (mypy)"),
        (["pytest", "tests/", "-v"], "Tests (pytest)"),
    ]

    results: list[tuple[str, bool]] = []
    for cmd, desc in checks:
        results.append((desc, run(cmd, desc)))

    print(f"\n{'=' * 60}")
    print("  SUMMARY")
    print(f"{'=' * 60}")
    all_passed = True
    for desc, passed in results:
        status = "PASS" if passed else "FAIL"
        print(f"  [{status}] {desc}")
        if not passed:
            all_passed = False

    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    main()