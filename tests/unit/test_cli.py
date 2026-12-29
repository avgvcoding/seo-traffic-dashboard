from pathlib import Path

import pytest

import gsc
from gsc import cli


def test_console_script_runs_the_packaged_app_locally(monkeypatch: pytest.MonkeyPatch) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr(cli, "_streamlit", calls.append)
    monkeypatch.setattr("sys.argv", ["gsc-dashboard", "--server.port=8600"])
    cli.main()
    assert gsc.__file__ is not None
    assert calls == [
        [
            "run",
            str(Path(gsc.__file__).with_name("app.py")),
            "--server.address=127.0.0.1",
            "--server.maxUploadSize=5",
            "--browser.gatherUsageStats=false",
            "--client.showErrorDetails=none",
            "--server.port=8600",
        ]
    ]
