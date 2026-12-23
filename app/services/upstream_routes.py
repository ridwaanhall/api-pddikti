"""Upstream endpoint paths, stored encrypted.

The repository is public and the source's endpoint paths are not, so they live in
`upstream_routes.enc`, a Fernet token of a JSON object `{route name: path template}`.
`UPSTREAM_ROUTES_KEY` decrypts it at startup. The rest of the code only uses route names.

Edit the file with `scripts/upstream_routes.py`.
"""

import json
from pathlib import Path

from cryptography.fernet import Fernet, InvalidToken


ROUTES_FILE = Path(__file__).with_name("upstream_routes.enc")


def encrypt_routes(routes: dict[str, str], key: str) -> bytes:
    return Fernet(key).encrypt(json.dumps(routes).encode())


def load_routes(key: str, path: Path = ROUTES_FILE) -> dict[str, str]:
    """The decrypted routes, or none at all when no key is configured."""
    if not key:
        return {}
    try:
        return json.loads(Fernet(key).decrypt(path.read_bytes()))
    except (InvalidToken, ValueError):
        raise RuntimeError(
            f"UPSTREAM_ROUTES_KEY is invalid or does not match {path.name}."
        ) from None
