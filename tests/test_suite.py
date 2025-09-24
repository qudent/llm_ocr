"""Unified test entry point for the OCR pipeline.

Usage examples:
    python tests/test_suite.py --single-page
    python tests/test_suite.py --all

The single-page mode runs the Qwen integration test against page 0 of
``tests/1702.00268v1_cut.pdf``. The ``--all`` mode iterates every
``tests/test_*.py`` script (excluding this aggregator) in alphabetical
order, mirroring the previous manual loop.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

TESTS_DIR = Path(__file__).parent


def run_single_page_test() -> None:
    """Invoke the single-page Qwen integration test."""
    # Importing lazily keeps dependency footprint minimal unless requested.
    from test_client_single_page import run_single_page_test

    run_single_page_test()


def run_all_tests() -> None:
    """Execute every script-style test in alphabetical order."""
    for script_path in sorted(TESTS_DIR.glob("test_*.py")):
        if script_path.name == Path(__file__).name:
            continue
        print(f"Running {script_path.name}", flush=True)
        subprocess.run([sys.executable, str(script_path)], check=True)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OCR pipeline test runner")
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument(
        "--single-page",
        action="store_true",
        help="Run the single-page Qwen integration test",
    )
    group.add_argument(
        "--all",
        action="store_true",
        help="Run every tests/test_*.py script (includes networked tests)",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> None:
    args = parse_args(argv)
    if args.single_page:
        run_single_page_test()
        return
    run_all_tests()


if __name__ == "__main__":
    main()
