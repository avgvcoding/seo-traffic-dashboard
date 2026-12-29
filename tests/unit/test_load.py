import io
import zipfile

import pytest

from gsc.load import LoadError, load_export, unzip
from gsc.sample_data import generate
from gsc.warehouse import check_periods

HEAD = "Clicks,Impressions,CTR,Position\n"


def files(**override: bytes) -> dict[str, bytes]:
    base = {
        "Chart.csv": (
            "Date," + HEAD + '2026-12-02,"1,200",40000,3%,8.5\n2026-12-01,32,1000,3.2%,9\n'
        ).encode(),
        "Queries.csv": ("Top queries," + HEAD + "rose,1,10,10%,2\n").encode(),
        "Pages.csv": ("Top pages," + HEAD + "https://example.com/,1,10,10%,2\n").encode(),
    }
    return {**base, **override}


def test_cleaning() -> None:
    d = load_export(files()).daily
    assert list(d["clicks"]) == [32, 1200]
    assert d["ctr"].iloc[0] == pytest.approx(0.032)
    assert str(d["date"].iloc[0].date()) == "2026-12-01"


def test_bom() -> None:
    f = files()
    f["Queries.csv"] = b"\xef\xbb\xbf" + f["Queries.csv"]
    assert load_export(f).queries["query"].iloc[0] == "rose"


def test_missing_file() -> None:
    f = files()
    del f["Pages.csv"]
    with pytest.raises(LoadError, match=r"Pages\.csv"):
        load_export(f)


def test_compare_mode_export() -> None:
    bad = b"Top queries,Last 28 days Clicks,Previous 28 days Clicks\nrose,1,2\n"
    with pytest.raises(LoadError, match=r"Queries\.csv.*Clicks"):
        load_export(files(**{"Queries.csv": bad}))


def test_names_ignore_case() -> None:
    f = {name.upper(): data for name, data in files().items()}
    assert len(load_export(f).pages) == 1


@pytest.mark.parametrize(
    "bad",
    [
        b"",
        b"\xff\xfe\x00",
        ("Top pages," + HEAD + "x,abc,10,10%,2\n").encode(),
        ("Top pages," + HEAD + "x,,10,10%,2\n").encode(),
        ("Top pages," + HEAD + "x,1.5,10,10%,2\n").encode(),
    ],
)
def test_unreadable_values(bad: bytes) -> None:
    with pytest.raises(LoadError, match=r"Pages\.csv"):
        load_export(files(**{"Pages.csv": bad}))


def test_bad_date() -> None:
    bad = ("Date," + HEAD + "soon,1,10,10%,2\n").encode()
    with pytest.raises(LoadError, match=r"Chart\.csv"):
        load_export(files(**{"Chart.csv": bad}))


def test_zip_and_sample() -> None:
    cur, _ = generate()
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for name, data in cur.items():
            z.writestr(name, data)
    assert len(load_export(unzip(buf.getvalue())).daily) == 28


def test_oversized_member() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("Chart.csv", b"0" * (5 * 1024 * 1024 + 1))
    with pytest.raises(LoadError, match="too large"):
        unzip(buf.getvalue())


def test_not_a_zip() -> None:
    with pytest.raises(LoadError, match="zip"):
        unzip(b"hello")


def test_blank_rates_without_impressions() -> None:
    pages = ("Top pages," + HEAD + "x,0,0,,\n").encode()
    row = load_export(files(**{"Pages.csv": pages})).pages.iloc[0]
    assert (row["ctr"], row["position"]) == (0.0, 0.0)


@pytest.mark.parametrize("row", ["x,0,10,,2", "x,0,10,0%,", "x,0,0,abc,2"])
def test_blank_rates_still_rejected(row: str) -> None:
    pages = ("Top pages," + HEAD + row + "\n").encode()
    with pytest.raises(LoadError, match=r"Pages\.csv"):
        load_export(files(**{"Pages.csv": pages}))


@pytest.mark.parametrize("name", ["Chart.csv", "Queries.csv", "Pages.csv"])
def test_oversized_loose_file(name: str) -> None:
    with pytest.raises(LoadError, match="too large"):
        load_export(files(**{name: b"0" * (5 * 1024 * 1024 + 1)}))


def test_duplicate_names_in_zip() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("cur/Chart.csv", "a")
        archive.writestr("prev/chart.csv", "b")
    with pytest.raises(LoadError, match=r"Chart\.csv"):
        unzip(buf.getvalue())


def test_duplicate_unknown_names_in_zip_are_ignored() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as archive:
        archive.writestr("cur/Devices.csv", "a")
        archive.writestr("prev/Devices.csv", "b")
    assert unzip(buf.getvalue()) == {}


def _queries(*rows: str) -> dict[str, bytes]:
    return files(**{"Queries.csv": ("Top queries," + HEAD + "\n".join(rows) + "\n").encode()})


@pytest.mark.parametrize("column", range(4))
@pytest.mark.parametrize(
    "value",
    [
        "9223372036854775807",
        "-9223372036854775807",
        "18446744073709551616",
        "1000000000001",
        "1e300",
        "-1e300",
        "1e400",
        "9" * 400,
        "inf",
        "-inf",
        "Infinity",
        "nan",
        "NaN",
    ],
)
def test_adversarial_numbers_are_rejected(column: int, value: str) -> None:
    fields = ["1", "10", "10", "2"]
    fields[column] = value
    with pytest.raises(LoadError, match=r"Queries\.csv"):
        load_export(_queries(*[",".join(["rose", *fields])] * 3))


def test_largest_accepted_count_fits_sqlite() -> None:
    row = "rose,1000000000000,1000000000000,100%,1"
    period = load_export(_queries(*[row] * 3))
    assert period.queries["clicks"].sum() == 3 * 10**12
    assert check_periods(period, period)["query_clicks_over_daily"] == 2


def _broken_zip(method: int, offset: int, patch: bytes) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", method) as archive:
        archive.writestr("Chart.csv", "Date,Clicks\n" * 200)
    data = bytearray(buf.getvalue())
    data[offset : offset + len(patch)] = patch
    return bytes(data)


# A member's data starts after the 30-byte local header and the 9-byte name.
@pytest.mark.parametrize(
    "method, offset",
    [(zipfile.ZIP_DEFLATED, 39), (zipfile.ZIP_BZIP2, 39), (zipfile.ZIP_LZMA, 48)],
)
def test_corrupt_compressed_member(method: int, offset: int) -> None:
    with pytest.raises(LoadError, match="Could not read the zip file"):
        unzip(_broken_zip(method, offset, b"\xff" * 16))


def test_encrypted_member() -> None:
    data = bytearray(_broken_zip(zipfile.ZIP_STORED, 0, b""))
    # Bit 0 of the flags, in the local header and in the central directory.
    data[6] |= 1
    data[data.index(b"PK\x01\x02") + 8] |= 1
    with pytest.raises(LoadError, match="encrypted"):
        unzip(bytes(data))


def test_bad_member_name_encoding() -> None:
    data = bytearray(_broken_zip(zipfile.ZIP_STORED, 0, b""))
    entry = data.index(b"PK\x01\x02")
    data[entry + 9] |= 0x08  # the name is marked as UTF-8
    data[entry + 46] = 0xFF
    with pytest.raises(LoadError, match="Could not read the zip file"):
        unzip(bytes(data))


def test_bad_central_directory_offset() -> None:
    data = bytearray(_broken_zip(zipfile.ZIP_STORED, 0, b""))
    # A larger directory size than the real one makes zipfile seek before the start.
    end = data.index(b"PK\x05\x06")
    data[end + 16 : end + 20] = (10_000).to_bytes(4, "little")
    with pytest.raises(LoadError, match="Could not read the zip file"):
        unzip(bytes(data))
