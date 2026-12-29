import io
from pathlib import Path

import pandas as pd
import pytest

from gsc.sample_data import PLANTED_PAGE, generate, main


def read(files: dict[str, bytes], name: str) -> pd.DataFrame:
    return pd.read_csv(io.BytesIO(files[name]))


def test_layout() -> None:
    cur, prev = generate()
    for files in (cur, prev):
        assert set(files) == {"Chart.csv", "Queries.csv", "Pages.csv"}
        chart = read(files, "Chart.csv")
        assert list(chart.columns) == ["Date", "Clicks", "Impressions", "CTR", "Position"]
        assert read(files, "Queries.csv").columns[0] == "Top queries"
        assert read(files, "Pages.csv").columns[0] == "Top pages"
        assert len(chart) == 28
        assert chart["CTR"].str.endswith("%").all()


def test_periods_are_consecutive() -> None:
    cur, prev = generate()
    gap = pd.to_datetime(read(cur, "Chart.csv")["Date"].min()) - pd.to_datetime(
        read(prev, "Chart.csv")["Date"].max()
    )
    assert gap.days == 1


def test_repeatable() -> None:
    assert generate(1) == generate(1)


def test_planted_drop() -> None:
    cur, prev = generate()
    for files, ctr in ((cur, "2%"), (prev, "6%")):
        row = read(files, "Pages.csv").set_index("Top pages").loc[PLANTED_PAGE]
        assert (row["Impressions"], row["CTR"]) == (9000, ctr)


def test_main_writes_zips(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.chdir(tmp_path)
    main()
    assert (tmp_path / "sample_current.zip").stat().st_size > 0
    assert (tmp_path / "sample_previous.zip").stat().st_size > 0
