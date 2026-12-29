"""Load and clean Google Search Console CSV exports."""

import io
import lzma
import zipfile
import zlib
from collections.abc import Iterable, Mapping
from dataclasses import dataclass

import numpy as np
import pandas as pd

_NAMES = ("Chart.csv", "Queries.csv", "Pages.csv")
_METRICS = ("Clicks", "Impressions", "CTR", "Position")
# Per file. .streamlit/config.toml repeats this and a test keeps the two equal.
MAX_UPLOAD_MB = 5
_MAX_BYTES = MAX_UPLOAD_MB * 1024 * 1024
# Far above any real export, and small enough that sums over a whole file fit SQLite integers.
_MAX_VALUE = 10**12


class LoadError(ValueError):
    """An export could not be read."""


@dataclass
class Period:
    daily: pd.DataFrame
    queries: pd.DataFrame
    pages: pd.DataFrame


def check_duplicates(names: Iterable[str]) -> None:
    """Reject a known file given twice, which would otherwise silently keep only one."""
    given = [name.lower() for name in names]
    for name in _NAMES:
        if given.count(name.lower()) > 1:
            raise LoadError(f"{name} appears more than once; give one per period")


def unzip(data: bytes) -> dict[str, bytes]:
    """Return the known CSV files in a zip, keyed by base name, without writing to disk."""
    wanted = {name.lower() for name in _NAMES}
    found: dict[str, bytes] = {}
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            check_duplicates(info.filename.rsplit("/", 1)[-1] for info in archive.infolist())
            for info in archive.infolist():
                name = info.filename.rsplit("/", 1)[-1]
                if name.lower() not in wanted:
                    continue
                if info.file_size > _MAX_BYTES:
                    raise LoadError(f"{name} is too large (over {MAX_UPLOAD_MB} MB)")
                found[name] = archive.read(info)
    except LoadError:
        raise
    # A damaged archive surfaces as many types: each codec has its own, and zipfile raises
    # ValueError for bad offsets and names, and RuntimeError for encrypted members.
    except (
        zipfile.BadZipFile,
        zlib.error,
        lzma.LZMAError,
        EOFError,
        OSError,
        ValueError,
        RuntimeError,
        NotImplementedError,
    ) as error:
        raise LoadError(f"Could not read the zip file: {error}") from error
    return found


def _numbers(column: "pd.Series[str]", name: str) -> "pd.Series[float]":
    text = column.str.replace(",", "", regex=False).str.replace("%", "", regex=False)
    values = pd.to_numeric(text, errors="coerce").astype("float64")
    if not np.isfinite(values).all():
        raise LoadError(f"{name}: unreadable value in column {column.name}")
    if (values.abs() > _MAX_VALUE).any():
        raise LoadError(f"{name}: value out of range in column {column.name}")
    return values


def _table(name: str, data: bytes, first_column: str, label: str) -> pd.DataFrame:
    try:
        raw = pd.read_csv(io.BytesIO(data), encoding="utf-8-sig", dtype=str, keep_default_na=False)
    except (pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
        raise LoadError(f"{name}: not a readable CSV file") from error
    missing = [column for column in (first_column, *_METRICS) if column not in raw.columns]
    if missing:
        raise LoadError(f"{name}: missing columns {', '.join(missing)}")
    # pandas turns surplus leading fields into an index instead of failing.
    if not isinstance(raw.index, pd.RangeIndex):
        raise LoadError(f"{name}: rows have more fields than the header")

    table = pd.DataFrame({label: raw[first_column]})
    for column in ("Clicks", "Impressions"):
        values = _numbers(raw[column], name)
        if (values % 1 != 0).any():
            raise LoadError(f"{name}: unreadable value in column {column}")
        table[column.lower()] = values.astype("int64")
    # Rows never shown may leave the rates blank.
    unseen = table["impressions"] == 0
    ctr, position = (raw[c].mask(unseen & (raw[c] == ""), "0") for c in ("CTR", "Position"))
    table["ctr"] = _numbers(ctr, name) / 100
    table["position"] = _numbers(position, name)
    return table


def load_export(files: Mapping[str, bytes]) -> Period:
    """Clean one export given as file name to CSV bytes."""
    by_name = {name.lower(): data for name, data in files.items()}
    missing = [name for name in _NAMES if name.lower() not in by_name]
    if missing:
        raise LoadError(f"Missing files: {', '.join(missing)}")
    for name in _NAMES:
        if len(by_name[name.lower()]) > _MAX_BYTES:
            raise LoadError(f"{name} is too large (over {MAX_UPLOAD_MB} MB)")
    chart, queries, pages = (by_name[name.lower()] for name in _NAMES)

    daily = _table("Chart.csv", chart, "Date", "date")
    try:
        daily["date"] = pd.to_datetime(daily["date"], format="%Y-%m-%d")
    except ValueError as error:
        raise LoadError("Chart.csv: unreadable value in column Date") from error
    if daily["date"].isna().any():
        raise LoadError("Chart.csv: unreadable value in column Date")

    return Period(
        daily=daily.sort_values("date", ignore_index=True),
        queries=_table("Queries.csv", queries, "Top queries", "query"),
        pages=_table("Pages.csv", pages, "Top pages", "page"),
    )
