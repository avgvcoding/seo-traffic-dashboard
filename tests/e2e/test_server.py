import socket
import subprocess
import sys
import time
from pathlib import Path
from urllib.request import urlopen

_ROOT = Path(__file__).resolve().parents[2]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return int(sock.getsockname()[1])


def test_server_reports_healthy() -> None:
    port = _free_port()
    command = [sys.executable, "-m", "streamlit", "run", "app.py"]
    options = [
        "--server.headless=true",
        "--server.address=127.0.0.1",
        f"--server.port={port}",
        "--browser.gatherUsageStats=false",
    ]
    server = subprocess.Popen(
        command + options, cwd=_ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    try:
        deadline = time.monotonic() + 60
        body = b""
        while not body and time.monotonic() < deadline:
            assert server.poll() is None, "server exited early"
            try:
                url = f"http://127.0.0.1:{port}/_stcore/health"
                with urlopen(url, timeout=2) as response:
                    body = response.read()
            except OSError:
                time.sleep(0.5)
        assert body == b"ok"
    finally:
        server.terminate()
        server.wait(timeout=30)
