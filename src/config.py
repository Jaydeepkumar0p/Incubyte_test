"""Central configuration, read once from environment variables.

Locally, values are read from a .env file in the project root (a tiny built-in
loader, so no extra package is needed). Real environment variables, such as the
ones set on Render, always take priority over the file.
"""
import os
from pathlib import Path


def _load_env_file() -> None:
    path = Path(__file__).resolve().parent.parent / ".env"
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


_load_env_file()


def _flag(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


# --- Database -------------------------------------------------------------
MONGODB_URI = os.getenv("MONGODB_URI", "mongodb://localhost:27017")
MONGODB_DB = os.getenv("MONGODB_DB", "event_booking")

# --- JWT ------------------------------------------------------------------
# The signing secret must come from the environment and be long and random.
SECRET_KEY = os.getenv("SECRET_KEY", "")
if len(SECRET_KEY) < 32:
    raise RuntimeError(
        "SECRET_KEY is missing or shorter than 32 characters. Generate one with:\n"
        '  python -c "import secrets; print(secrets.token_urlsafe(64))"'
    )

# The algorithm is fixed in code, NOT configurable: a configurable algorithm is a
# classic route to algorithm-confusion attacks.
JWT_ALGORITHM = "HS256"
JWT_ISSUER = "event-ticket-booking-api"
ACCESS_TOKEN_MINUTES = int(os.getenv("ACCESS_TOKEN_MINUTES", "30"))

# --- Cookie ---------------------------------------------------------------
# The frontend is served by this same app (same origin), so "lax" is enough.
COOKIE_NAME = "access_token"
COOKIE_SECURE = _flag("COOKIE_SECURE", True)  # set false only for local http dev
COOKIE_SAMESITE = "lax"

# --- Access control -------------------------------------------------------
# Anyone registering with one of these emails becomes an admin.
ADMIN_EMAILS = {e.strip().lower() for e in os.getenv("ADMIN_EMAILS", "").split(",") if e.strip()}
