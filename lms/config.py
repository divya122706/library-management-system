"""Configuration from environment variables, optionally loaded from a local .env file."""
import os
from pathlib import Path


def _load_dotenv(path: Path) -> None:
    """Tiny .env reader (KEY=VALUE lines). Real environment variables take precedence."""
    if not path.exists():
        return
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        os.environ.setdefault(key.strip(), value.strip().strip('"').strip("'"))


def _int(name: str, default: int) -> int:
    try:
        return int(os.getenv(name, default))
    except ValueError:
        return default


_load_dotenv(Path(__file__).resolve().parent.parent / ".env")

DB_HOST = os.getenv("LMS_DB_HOST", "localhost")
DB_PORT = _int("LMS_DB_PORT", 3306)
DB_USER = os.getenv("LMS_DB_USER", "lms_user")
DB_PASSWORD = os.getenv("LMS_DB_PASSWORD", "")
DB_NAME = os.getenv("LMS_DB_NAME", "library_db")
LOAN_PERIOD_DAYS = max(1, _int("LMS_LOAN_PERIOD_DAYS", 14))
