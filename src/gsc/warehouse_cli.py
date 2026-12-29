"""Command line output for ``python -m gsc.warehouse``."""

import sys
from collections.abc import Sequence
from contextlib import closing
from pathlib import Path

from gsc import warehouse
from gsc.load import LoadError, Period, load_export, unzip
from gsc.sample_data import generate

_SHOWN_ROWS = 3


def _load_zip(label: str, path: str) -> tuple[dict[str, bytes], Period]:
    try:
        exports = unzip(Path(path).read_bytes())
        return exports, load_export(exports)
    except (LoadError, OSError) as error:
        raise SystemExit(f"{label} export {path}: {error}") from error


def _print_checks(offenders: dict[str, list[str]]) -> None:
    for name, rows in offenders.items():
        print(f"{name}: {len(rows)}")
        for row in rows[:_SHOWN_ROWS]:
            print(f"  {row}")
        if len(rows) > _SHOWN_ROWS:
            print(f"  ... {len(rows) - _SHOWN_ROWS} more")


def _print_reconciliation(results: list[warehouse.Reconciliation]) -> None:
    print("\nReconciliation (raw CSV / parsed / loaded table; impressions parsed / loaded)")
    for item in results:
        status = "ok" if item.matches else "MISMATCH"
        print(
            f"{item.period} {item.table}: {status} "
            f"(rows {item.raw[0]}/{item.parsed[0]}/{item.loaded[0]}, "
            f"clicks {item.raw[1]}/{item.parsed[1]}/{item.loaded[1]}, "
            f"impressions {item.parsed[2]}/{item.loaded[2]})"
        )


def main(argv: Sequence[str] | None = None) -> None:
    """Check two export zips, or the sample data if none are given.

    Exits with status 1 if a check or the reconciliation fails, or the input cannot be read.
    """
    paths = sys.argv[1:] if argv is None else list(argv)
    if not paths:
        current_files, previous_files = generate()
        current, previous = load_export(current_files), load_export(previous_files)
    elif len(paths) == 2:
        current_files, current = _load_zip("Current", paths[0])
        previous_files, previous = _load_zip("Previous", paths[1])
    else:
        raise SystemExit("Usage: python -m gsc.warehouse [current.zip previous.zip]")
    with closing(warehouse.connect(current, previous)) as con:
        offenders = warehouse.offending_rows(con)
        results = warehouse.reconcile(con, current, previous, current_files, previous_files)

    _print_checks(offenders)
    _print_reconciliation(results)
    if any(offenders.values()) or not all(item.matches for item in results):
        sys.exit(1)
