from __future__ import annotations

import os
from pathlib import Path


def load_local_env(env_path: Path | None = None) -> None:
    """Load key=value pairs from a local .env file without overriding os.environ."""
    target = env_path or (Path(__file__).resolve().parent.parent / ".env")
    if not target.is_file():
        return

    for raw_line in target.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        if key:
            os.environ.setdefault(key, value)


load_local_env()

ENVIRONMENT = os.getenv("PLAYWRIGHT_ENV", "qa").strip().lower() or "qa"
DEFAULT_BASE_URL = f"http://dbtm-{ENVIRONMENT}-admin.poweredsportstech.com/"
BASE_URL = os.getenv("PLAYWRIGHT_BASE_URL", DEFAULT_BASE_URL).rstrip("/") + "/"

QA_MUTATION_ALLOWED_BASE_URLS = frozenset(
    {
        "http://dbtm-qa-admin.poweredsportstech.com/",
        "http://dbtm-stage-admin.poweredsportstech.com/",
        # "https://dbtm-stage-admin.poweredsportstech.com/",
    }
)

BATCH_ACTIVITIES = tuple(
    activity.strip()
    for activity in os.getenv(
        "PLAYWRIGHT_BATCH_ACTIVITIES",
        "2Gate 10 Meter Sprint (0-10)",
    ).split(",")
    if activity.strip()
)

USERS = {
    "admin": {
        "email": os.getenv("PLAYWRIGHT_ADMIN_EMAIL", "").strip(),
        "password": os.getenv("PLAYWRIGHT_ADMIN_PASSWORD", ""),
        "display_name": os.getenv("PLAYWRIGHT_ADMIN_DISPLAY_NAME", "Tia Agrawal").strip(),
    }
}

DEFAULT_TRAINER_SELF_NAME = os.getenv(
    "PLAYWRIGHT_TRAINER_SELF_NAME",
    f"{USERS['admin']['display_name']} (Self)",
).strip()

DEFAULT_BATCH_NAME = os.getenv("PLAYWRIGHT_DEFAULT_BATCH_NAME", "").strip()


def get_admin_credentials() -> tuple[str, str]:
    """Return regular admin credentials or raise ValueError if unset."""
    email = USERS["admin"]["email"]
    password = USERS["admin"]["password"]
    if not email or not password:
        raise ValueError(
            "Set PLAYWRIGHT_ADMIN_EMAIL and PLAYWRIGHT_ADMIN_PASSWORD "
            "(in .env or environment variables) to an active QA or Preprod admin account."
        )
    return email, password


def get_centre_admin_credentials() -> tuple[str, str]:
    """Return centre superadmin credentials or raise ValueError if unset."""
    email = os.getenv("superadmin@gmail.com", "").strip()
    password = os.getenv("User@123", "")
    if not email or not password:
        raise ValueError(
            "Set PLAYWRIGHT_CENTRE_ADMIN_EMAIL and PLAYWRIGHT_CENTRE_ADMIN_PASSWORD "
            "(in .env or environment variables) for centre-admin tests."
        )
    return email, password
