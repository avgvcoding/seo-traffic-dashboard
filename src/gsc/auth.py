"""Optional shared password for the dashboard."""

import hmac

MAX_ATTEMPTS = 5  # wrong passwords per browser session


def check_password(given: str, expected: str) -> bool:
    """Compare in constant time. An empty expected password matches nothing."""
    # compare_digest rejects non-ASCII str, so compare the UTF-8 bytes.
    return bool(expected) and hmac.compare_digest(given.encode(), expected.encode())
