import io
import zipfile

from gsc.drops import ctr_drops
from gsc.groups import group_queries
from gsc.insights import insights
from gsc.load import load_export, unzip
from gsc.sample_data import PLANTED_PAGE, generate


def _zip(files: dict[str, bytes]) -> bytes:
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in files.items():
            archive.writestr(name, data)
    return buffer.getvalue()


def test_sample_zips_to_insights() -> None:
    current, previous = (load_export(unzip(_zip(files))) for files in generate())
    drops = ctr_drops(current.pages, previous.pages, "page")
    assert drops.iloc[0]["page"] == PLANTED_PAGE
    findings = insights(current, previous, drops, group_queries(current.queries))
    assert any(PLANTED_PAGE in finding for finding in findings)
