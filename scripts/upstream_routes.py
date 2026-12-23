"""Edit the encrypted upstream routes.

    uv run python -m scripts.upstream_routes new-key   # print a new key
    uv run python -m scripts.upstream_routes decrypt   # write upstream_routes.json
    uv run python -m scripts.upstream_routes encrypt   # encrypt it again, then delete it

`upstream_routes.json` is git-ignored. Never commit it.
"""

import argparse
import json
from pathlib import Path

from cryptography.fernet import Fernet

from app.core.config import get_settings
from app.services.upstream_routes import ROUTES_FILE, encrypt_routes, load_routes


PLAIN_FILE = Path("upstream_routes.json")


def main() -> None:
    parser = argparse.ArgumentParser(description="Edit the encrypted upstream routes.")
    parser.add_argument("command", choices=["new-key", "decrypt", "encrypt"])
    command = parser.parse_args().command

    if command == "new-key":
        print(Fernet.generate_key().decode())
        return

    key = get_settings().upstream_routes_key.get_secret_value()
    if not key:
        parser.error("UPSTREAM_ROUTES_KEY is not set")

    if command == "decrypt":
        PLAIN_FILE.write_text(json.dumps(load_routes(key), indent=4) + "\n", encoding="utf-8")
        print(f"Wrote {PLAIN_FILE}")
    else:
        routes = json.loads(PLAIN_FILE.read_text(encoding="utf-8"))
        ROUTES_FILE.write_bytes(encrypt_routes(routes, key))
        PLAIN_FILE.unlink()
        print(f"Encrypted {len(routes)} routes and deleted {PLAIN_FILE}")


if __name__ == "__main__":
    main()
