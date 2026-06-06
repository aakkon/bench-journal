from __future__ import annotations

import argparse

from bench_journal.app import run


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Collect test bench logs and generate Excel journal reports.")
    parser.add_argument("--dry-run", action="store_true", help="Show what would be done without copying files.")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    run(dry_run=args.dry_run if args.dry_run else None)
