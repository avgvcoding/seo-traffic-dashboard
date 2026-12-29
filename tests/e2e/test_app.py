import io
import json
import tomllib
import zipfile
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from gsc.groups import classify
from gsc.load import MAX_UPLOAD_MB, LoadError
from gsc.sample_data import PLANTED_PAGE, generate
from gsc.service import read_upload
from gsc.ui import sidebar


def _app() -> AppTest:
    return AppTest.from_file("../../app.py", default_timeout=30)


def _zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def _upload(
    monkeypatch: pytest.MonkeyPatch, current: dict[str, bytes], previous: dict[str, bytes]
) -> AppTest:
    uploads = {"Current period": current, "Previous period": previous}
    monkeypatch.setattr(sidebar, "_uploader", lambda label: list(uploads[label].items()))
    at = _app().run()
    return at.sidebar.checkbox[0].uncheck().run()


def test_sample_dashboard_renders() -> None:
    at = _app().run()
    assert not at.exception
    assert [m.label for m in at.metric] == ["Clicks", "Impressions", "CTR", "Avg position"]
    assert [t.label for t in at.tabs] == [
        "Trends",
        "Top Pages",
        "CTR Drops",
        "Keyword Groups",
        "Insights",
    ]
    assert any("sample data" in i.value.lower() for i in at.info)
    assert not at.error
    assert not at.warning
    assert len(at.get("plotly_chart")) == 3
    assert any(PLANTED_PAGE in t.value for t in at.text)
    position = at.metric[3]
    expected = position.proto.GREEN if position.delta.startswith("-") else position.proto.RED
    assert position.proto.color == expected


def test_nothing_uploaded_prompts_and_stops() -> None:
    at = _app().run()
    at = at.sidebar.checkbox[0].uncheck().run()
    assert not at.exception
    assert not at.error
    assert not at.metric
    assert not at.tabs
    assert any("upload" in i.value.lower() for i in at.info)


def test_uploaded_zips_render_without_sample_label(monkeypatch: pytest.MonkeyPatch) -> None:
    current, previous = generate()
    at = _upload(monkeypatch, {"a.zip": _zip(current)}, {"b.ZIP": _zip(previous)})
    assert not at.exception
    assert len(at.metric) == 4
    assert not any("sample data" in i.value.lower() for i in at.info)


def test_unreadable_upload_shows_error(monkeypatch: pytest.MonkeyPatch) -> None:
    current, _ = generate()
    at = _upload(monkeypatch, current, {"Chart.csv": b"x"})
    assert not at.exception
    assert "Missing files" in at.error[0].value
    assert "Previous period" in at.error[0].value
    assert not at.metric


def test_warnings_and_empty_tables(monkeypatch: pytest.MonkeyPatch) -> None:
    header = b"%s,Clicks,Impressions,CTR,Position\n"
    empty = {
        "Chart.csv": header % b"Date",
        "Queries.csv": header % b"Top queries",
        "Pages.csv": header % b"Top pages",
    }
    current = dict(empty)
    current["Chart.csv"] += b"2026-10-01,20,10,200%,5\n"
    at = _upload(monkeypatch, current, empty)
    assert not at.exception
    warnings = " ".join(w.value for w in at.warning)
    assert "1 day and the previous period 0 days" in warnings
    assert "clicks over impressions (1 row)" in warnings
    assert [m.delta for m in at.metric] == ["", "", "", ""]
    messages = " ".join(i.value for i in at.info)
    assert "No pages" in messages
    assert "No queries" in messages


def test_emptied_word_input_matches_nothing() -> None:
    at = _app().run()
    for box in at.sidebar.text_input:
        box.set_value(" , ,")
    at = at.run()
    assert not at.exception
    assert any('"other"' in t.value for t in at.text)


def test_parse_words_drops_blanks_and_keeps_symbols_literal() -> None:
    assert sidebar.parse_words("") == []
    assert sidebar.parse_words(" , ,") == []
    assert sidebar.parse_words(" a.b , how to,") == ["a.b", "how to"]
    rules = {"x": sidebar.parse_words("a.b")}
    assert classify("a.b shop", rules) == "x"
    assert classify("axb shop", rules) == "other"


def test_read_upload() -> None:
    current, _ = generate()
    assert read_upload([("e.zip", _zip(current))]) == current
    assert read_upload(list(current.items())) == current
    with pytest.raises(LoadError, match="one zip"):
        read_upload([("e.zip", _zip(current)), *current.items()])


@pytest.mark.parametrize("second", ["Chart.csv", "CHART.CSV"])
def test_read_upload_duplicate_names(second: str) -> None:
    with pytest.raises(LoadError, match=r"Chart\.csv"):
        read_upload([("Chart.csv", b"a"), (second, b"b")])


def test_read_upload_ignores_duplicate_unknown_names() -> None:
    assert read_upload([("x.csv", b"a"), ("x.csv", b"b")]) == {"x.csv": b"b"}


def test_password_gate(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DASHBOARD_PASSWORD", "s3cret-té")
    at = _app().run()
    assert not at.exception
    assert [box.label for box in at.text_input] == ["Password"]
    assert not at.metric
    assert not at.error

    at = at.text_input[0].input("wrong").run()
    assert not at.metric
    assert "Wrong password" in at.error[0].value

    at = at.text_input[0].input("s3cret-té").run()
    assert not at.exception
    assert len(at.metric) == 4


def test_server_settings_are_local_and_limited() -> None:
    config = tomllib.loads((Path(__file__).parents[2] / ".streamlit/config.toml").read_text())
    assert config["server"] == {"address": "127.0.0.1", "maxUploadSize": MAX_UPLOAD_MB}
    assert config["client"] == {"showErrorDetails": "none"}
    assert config["browser"]["gatherUsageStats"] is False


def test_tables_have_readable_headers() -> None:
    at = _app().run()
    labels = {}
    for table in at.dataframe:
        for column, config in json.loads(table.proto.columns).items():
            if column != "_index":  # Streamlit's own entry for hide_index
                labels[column] = config.get("label")
    for table in at.dataframe:
        assert set(table.value.columns) <= set(labels)
    assert labels["prev_ctr"] == "Previous CTR"
    assert labels["clicks_lost"] == "Clicks lost"
    assert all(label and "_" not in label and label[0].isupper() for label in labels.values())


def _guess(at: AppTest, password: str) -> AppTest:
    return at.text_input[0].input(password).run()


def test_password_attempts_are_capped(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DASHBOARD_PASSWORD", "s3cret-test")
    at = _app().run()
    for attempt in range(5):
        at = _guess(at, f"wrong{attempt}")
    assert not at.exception
    assert not at.text_input
    assert "Too many wrong passwords" in at.error[0].value
    at = at.run()
    assert not at.text_input
    assert not at.metric
    # The cap is per session.
    assert len(_guess(_app().run(), "s3cret-test").metric) == 4


def test_fifth_attempt_may_be_right(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("DASHBOARD_PASSWORD", "s3cret-test")
    at = _app().run()
    for attempt in range(4):
        at = _guess(at, f"wrong{attempt}").run()
    assert len(_guess(at, "s3cret-test").metric) == 4


def test_swapped_periods_warn_once(monkeypatch: pytest.MonkeyPatch) -> None:
    current, previous = generate()
    at = _upload(monkeypatch, previous, current)
    assert [w.value for w in at.warning if "overlap" in w.value] == [
        "The current period does not start after the previous period ends, so the uploads "
        "may be swapped, the same, or overlapping."
    ]
    assert len(at.warning) == 1
