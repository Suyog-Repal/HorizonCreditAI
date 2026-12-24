"""Backend-only environment configuration. Never import this module in the frontend."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[2]
load_dotenv(ROOT / "backend" / ".env", override=False)
load_dotenv(ROOT / ".env", override=False)


def normalize_database_url(value: str) -> str:
    """Use psycopg 3 for PostgreSQL URLs provided by Neon and Render."""
    if value.startswith("postgres://"):
        return "postgresql+psycopg://" + value[len("postgres://"):]
    if value.startswith("postgresql://"):
        return "postgresql+psycopg://" + value[len("postgresql://"):]
    return value


def database_url(for_migrations: bool = False) -> str:
    raw = (os.getenv("MIGRATION_DATABASE_URL") if for_migrations else None) or os.getenv("DATABASE_URL")
    if not raw:
        raise RuntimeError("DATABASE_URL must be configured on the backend")
    url = normalize_database_url(raw)
    if os.getenv("APP_ENV", "development").lower() == "production" and not url.startswith("postgresql+psycopg://"):
        raise RuntimeError("Production DATABASE_URL must use PostgreSQL")
    return url


def cors_origins() -> list[str]:
    raw = os.getenv("FRONTEND_ORIGINS") or os.getenv("CORS_ORIGINS") or os.getenv("FRONTEND_ORIGIN") or "http://localhost:5173"
    return [origin.strip().rstrip("/") for origin in raw.split(",") if origin.strip()]


def demo_enabled() -> bool:
    default = "false" if os.getenv("APP_ENV", "development").lower() == "production" else "true"
    return os.getenv("DEMO_MODE", default).lower() == "true"
