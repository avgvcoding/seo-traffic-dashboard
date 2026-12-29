import pytest

from gsc.groups import DEFAULT_RULES
from gsc.load import LoadError
from gsc.sample_data import PLANTED_PAGE, generate
from gsc.service import cards, load_periods, load_sample, tab_data, warnings_for


def test_load_labels_the_failing_period() -> None:
    current, _ = generate()
    with pytest.raises(LoadError, match=r"^Previous period: Missing files"):
        load_periods(list(current.items()), [("Chart.csv", b"x")])


def test_load_uploads_matches_sample() -> None:
    current, previous = generate()
    loaded = load_periods(list(current.items()), list(previous.items()))
    assert loaded[0].daily.equals(load_sample()[0].daily)


def test_warnings() -> None:
    current, previous = load_sample()
    assert warnings_for(current, previous) == []
    swapped = warnings_for(previous, current)
    assert len(swapped) == 1 and "swapped" in swapped[0]


def test_cards() -> None:
    current, previous = load_sample()
    result = cards(current, previous)
    assert [card.label for card in result] == ["Clicks", "Impressions", "CTR", "Avg position"]
    assert [card.lower_is_better for card in result] == [False, False, False, True]
    assert all(card.delta for card in result)


def test_tab_data() -> None:
    current, previous = load_sample()
    data = tab_data(current, previous, 100, DEFAULT_RULES)
    assert data.page_drops.iloc[0]["page"] == PLANTED_PAGE
    assert data.top_pages["clicks"].is_monotonic_decreasing
    assert set(data.daily["period"]) == {"current", "previous"}
    assert data.daily["day"].min() == 1 and data.daily["day"].max() == 28
    assert any(PLANTED_PAGE in finding for finding in data.findings)
