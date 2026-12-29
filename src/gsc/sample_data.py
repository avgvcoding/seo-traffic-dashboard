"""Made-up Search Console data for a fictional plant shop."""

import random
import zipfile
from datetime import date, timedelta
from pathlib import Path

PLANTED_PAGE = "https://example.com/blog/indoor-plant-care"
_DAYS = 28
_FIRST_DAY = date(2026, 10, 1)
_QUERIES = (
    "greenleaf",
    "greenleaf nursery",
    "greenleaf coupon",
    "aloe vera price",
    "buy snake plant",
    "cheap indoor plants",
    "ceramic pot cost",
    "how to water a cactus",
    "how do i repot a monstera",
    "bonsai care guide",
    "plant nursery near me",
    "succulents nearby",
    "indoor plants",
    "money plant",
    "low light plants",
    "air purifying plants",
)
_PAGES = (
    "https://example.com/",
    "https://example.com/shop/indoor-plants",
    "https://example.com/shop/succulents",
    "https://example.com/shop/pots",
    "https://example.com/blog/cactus-watering",
    "https://example.com/blog/bonsai-guide",
    "https://example.com/contact",
)


def _percent(clicks: int, impressions: int) -> str:
    return f"{round(100 * clicks / impressions, 2):g}%" if impressions else "0%"


def _row(label: str, clicks: int, impressions: int, position: float) -> str:
    return f"{label},{clicks},{impressions},{_percent(clicks, impressions)},{position:.1f}"


def _csv(first_column: str, rows: list[str]) -> bytes:
    return "\n".join([f"{first_column},Clicks,Impressions,CTR,Position", *rows, ""]).encode()


def _period(rng: random.Random, start: date, current: bool) -> dict[str, bytes]:
    chart = []
    total_clicks = 0
    for offset in range(_DAYS):
        impressions = rng.randint(5500, 6500) + (500 if current else 0)
        clicks = int(impressions * rng.uniform(0.022, 0.028))
        total_clicks += clicks
        day = start + timedelta(days=offset)
        chart.append(_row(day.isoformat(), clicks, impressions, rng.uniform(12, 16)))

    # Query clicks stay under the period total, as in a real export.
    share = total_clicks // (len(_QUERIES) * 2)
    queries = []
    for query in _QUERIES:
        impressions = rng.randint(3000, 8000)
        clicks = rng.randint(share // 2, share)
        queries.append(_row(query, clicks, impressions, rng.uniform(1, 20)))

    pages = []
    for index, page in enumerate(_PAGES):
        impressions = 2000 + index * 900 + rng.randint(0, 100)
        ctr = 0.02 + index * 0.004 + rng.uniform(-0.002, 0.002)
        pages.append(_row(page, round(impressions * ctr), impressions, rng.uniform(3, 18)))
    planted_ctr = 0.02 if current else 0.06
    position = 8.4 if current else 5.1
    pages.append(_row(PLANTED_PAGE, round(9000 * planted_ctr), 9000, position))

    return {
        "Chart.csv": _csv("Date", chart),
        "Queries.csv": _csv("Top queries", queries),
        "Pages.csv": _csv("Top pages", pages),
    }


def generate(seed: int = 42) -> tuple[dict[str, bytes], dict[str, bytes]]:
    """Return (current, previous) exports as file name to CSV bytes."""
    rng = random.Random(seed)
    previous = _period(rng, _FIRST_DAY, current=False)
    current = _period(rng, _FIRST_DAY + timedelta(days=_DAYS), current=True)
    return current, previous


def main() -> None:
    """Write the two sample exports as zip files in the current folder."""
    for name, files in zip(("current", "previous"), generate(), strict=True):
        with zipfile.ZipFile(Path(f"sample_{name}.zip"), "w") as archive:
            for file_name, data in files.items():
                archive.writestr(file_name, data)


if __name__ == "__main__":
    main()
