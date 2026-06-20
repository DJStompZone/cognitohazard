#!/usr/bin/env python3
"""Create local runtime config and development secret files for Cognitohazard."""
from __future__ import annotations

import secrets
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
LOCAL_ENV_PATH = PROJECT_ROOT / "local.env"
SECRETS_DIR = PROJECT_ROOT / "secrets"
DJANGO_SECRET_PATH = SECRETS_DIR / "django_secret_key.txt"
POSTGRES_PASSWORD_PATH = SECRETS_DIR / "postgres_password.txt"

LOCAL_ENV = """# Local-only non-secret runtime config for Docker Compose.
# Do not commit this file.

DJANGO_DEBUG=1
DJANGO_ALLOWED_HOSTS=localhost,127.0.0.1,backend
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173

POSTGRES_DB=cognitohazard
POSTGRES_USER=cognitohazard
POSTGRES_HOST=db
POSTGRES_PORT=5432

REDIS_URL=redis://redis:6379/0
VITE_API_BASE=http://localhost:8000/api
"""


def write_once(path: Path, contents: str) -> bool:
    """Write a file only when it does not already exist.

    Args:
        path: Destination file path.
        contents: File contents to write.

    Returns:
        True when the file was created, otherwise False.
    """
    if path.exists():
        return False
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(contents, encoding="utf-8")
    return True


def main() -> None:
    """Create local.env and random development secrets without overwriting them."""
    created = []

    if write_once(LOCAL_ENV_PATH, LOCAL_ENV):
        created.append(str(LOCAL_ENV_PATH.relative_to(PROJECT_ROOT)))

    django_secret = secrets.token_urlsafe(64) + "\n"
    if write_once(DJANGO_SECRET_PATH, django_secret):
        created.append(str(DJANGO_SECRET_PATH.relative_to(PROJECT_ROOT)))

    postgres_password = secrets.token_urlsafe(32) + "\n"
    if write_once(POSTGRES_PASSWORD_PATH, postgres_password):
        created.append(str(POSTGRES_PASSWORD_PATH.relative_to(PROJECT_ROOT)))

    if created:
        print("Created:")
        for item in created:
            print(f"  - {item}")
    else:
        print("No files created. Existing local config and secrets were left untouched.")

    print("\nNext:")
    print("  docker compose up --build")


if __name__ == "__main__":
    main()
