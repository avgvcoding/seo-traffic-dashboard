"""The gsc-dashboard command: start Streamlit on the packaged app."""

import sys
from pathlib import Path

from streamlit.web import cli as streamlit_cli

from gsc.load import MAX_UPLOAD_MB

# An installed wheel has no .streamlit/config.toml, so pass the same settings as flags.
_OPTIONS = (
    "--server.address=127.0.0.1",
    f"--server.maxUploadSize={MAX_UPLOAD_MB}",
    "--browser.gatherUsageStats=false",
    "--client.showErrorDetails=none",
)


def _streamlit(args: list[str]) -> None:
    streamlit_cli.main(args=args, prog_name="streamlit")


def main() -> None:
    """Run the dashboard; further arguments are passed to ``streamlit run``."""
    app = str(Path(__file__).with_name("app.py"))
    _streamlit(["run", app, *_OPTIONS, *sys.argv[1:]])


# For machines that block the generated gsc-dashboard launcher: python -m gsc.cli
if __name__ == "__main__":
    main()
