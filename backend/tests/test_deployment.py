import os
import subprocess
import sys
from pathlib import Path
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import sessionmaker
from app.config import cors_origins, database_url, normalize_database_url
from app.main import app, get_db

ROOT = Path(__file__).resolve().parents[2]


def test_postgres_configuration(monkeypatch):
    raw = "postgresql://user:password@db.example/neondb?sslmode=require"
    normalized = normalize_database_url(raw)
    assert normalized.startswith("postgresql+psycopg://")
    assert create_engine(normalized).dialect.name == "postgresql"
    monkeypatch.setenv("APP_ENV", "production")
    monkeypatch.setenv("DATABASE_URL", "sqlite:///local.db")
    try:
        database_url()
        assert False, "production SQLite should be rejected"
    except RuntimeError:
        pass
    monkeypatch.setenv("DATABASE_URL", raw)
    assert database_url() == normalized
    monkeypatch.setenv("FRONTEND_ORIGINS", "https://horizon.vercel.app, https://preview.vercel.app/")
    assert cors_origins() == ["https://horizon.vercel.app", "https://preview.vercel.app"]


@pytest.mark.parametrize("role", ["owner", "lender"])
def test_vercel_workspace_preflight(role):
    with TestClient(app) as client:
        response = client.options(
            f"/api/demo-login/{role}",
            headers={
                "Origin": "https://horizon-credit-ai-preview-abc.vercel.app",
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "content-type,authorization",
            },
        )
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "https://horizon-credit-ai-preview-abc.vercel.app"


@pytest.mark.parametrize("origin", ["https://not-vercel.example", "http://other.vercel.app", "https://other.vercel.app.evil.example"])
def test_unrelated_origin_preflight_is_rejected(origin):
    with TestClient(app) as client:
        response = client.options(
            "/api/demo-login/owner",
            headers={"Origin": origin, "Access-Control-Request-Method": "POST"},
        )
        assert response.status_code == 400
        assert "access-control-allow-origin" not in response.headers


@pytest.mark.parametrize(("cwd", "config"), [(ROOT, "backend/alembic.ini"), (ROOT / "backend", "alembic.ini")])
def test_postgres_migration_compiles_without_cloud_access(cwd, config):
    env = os.environ.copy()
    env.update({"APP_ENV": "production", "DATABASE_URL": "postgresql+psycopg://user:placeholder@localhost/neondb"})
    env.pop("MIGRATION_DATABASE_URL", None)
    result = subprocess.run([sys.executable, "-m", "alembic", "-c", config, "upgrade", "head", "--sql"], cwd=cwd, env=env, check=True, capture_output=True, text=True)
    assert "CREATE TABLE" in result.stdout
    assert "BIGINT" in result.stdout


def test_initial_migration_seed_and_readiness(tmp_path):
    path = tmp_path / "migrated.db"
    url = "sqlite:///" + path.as_posix()
    env = os.environ.copy()
    env.update({"DATABASE_URL": url, "MIGRATION_DATABASE_URL": url, "APP_ENV": "development", "PYTHONPATH": str(ROOT / "backend")})
    cmd = [sys.executable, "-m", "alembic", "-c", "backend/alembic.ini"]
    subprocess.run(cmd + ["upgrade", "head"], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
    subprocess.run(cmd + ["check"], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
    subprocess.run([sys.executable, "-m", "app.seed"], cwd=ROOT, env=env, check=True, capture_output=True, text=True)
    engine = create_engine(url, connect_args={"check_same_thread": False})
    assert "alembic_version" in inspect(engine).get_table_names()
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM vouchers")).scalar_one() == 761
    Session = sessionmaker(bind=engine)
    with Session() as db:
        app.dependency_overrides[get_db] = lambda: db
        try:
            with TestClient(app) as client:
                assert client.get("/api/health/live").status_code == 200
                assert client.get("/api/health/ready").status_code == 200
        finally:
            app.dependency_overrides.clear()
    engine.dispose()


def test_readiness_rejects_unmigrated_database(tmp_path):
    url = "sqlite:///" + (tmp_path / "empty.db").as_posix()
    engine = create_engine(url, connect_args={"check_same_thread": False})
    Session = sessionmaker(bind=engine)
    with Session() as db:
        app.dependency_overrides[get_db] = lambda: db
        try:
            with TestClient(app) as client:
                assert client.get("/api/health/live").status_code == 200
                assert client.get("/api/health/ready").status_code == 503
        finally:
            app.dependency_overrides.clear()
    engine.dispose()
