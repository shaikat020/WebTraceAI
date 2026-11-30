from datetime import datetime, timezone
import sqlite3
from types import SimpleNamespace
from fastapi.testclient import TestClient

from app.config import Settings
from app.main import create_app
from app.services.auth import AuthService
from app.services.orchestrator import ResearchOrchestrator
from app.services.storage import ResearchStorage, normalize_postgres_url


def _build_test_app(tmp_path):
    db_path = tmp_path / "auth_test.db"
    settings = Settings(
        gemini_api_key="",
        database_path=str(db_path),
        auth_secret_key="test-secret-key",
        _env_file=None,
    )
    app = create_app()
    storage = ResearchStorage(db_path)
    storage.init_db()
    return app, settings, storage


def test_register_login_and_per_user_history_isolation(tmp_path):
    app, settings, storage = _build_test_app(tmp_path)
    with TestClient(app) as client:
        app.state.storage = storage
        app.state.auth_service = AuthService(storage=storage, settings=settings)
        app.state.orchestrator = ResearchOrchestrator(settings=settings, storage=storage)

        # Unauthenticated research access is blocked
        assert client.get("/api/research").status_code == 401
        assert client.post("/api/research", json={"question": "Hello world"}).status_code == 401

        # Mismatched passwords rejected
        mismatch = client.post(
            "/api/auth/register",
            json={
                "name": "User One",
                "email": "one@example.com",
                "username": "user_one",
                "password": "secret123",
                "confirm_password": "different123",
            },
        )
        assert mismatch.status_code == 400

        # Register User A -> Login User A
        r1 = client.post(
            "/api/auth/register",
            json={
                "name": "User One",
                "email": "one@example.com",
                "username": "user_one",
                "password": "secret123",
                "confirm_password": "secret123",
            },
        )
        assert r1.status_code == 201
        assert r1.json()["user"]["username"] == "user_one"

        # Duplicate email rejected
        dup_email = client.post(
            "/api/auth/register",
            json={
                "name": "User One",
                "email": "one@example.com",
                "username": "user_one_alt",
                "password": "secret123",
                "confirm_password": "secret123",
            },
        )
        assert dup_email.status_code == 409

        # Duplicate username rejected
        dup_user = client.post(
            "/api/auth/register",
            json={
                "name": "User One",
                "email": "other@example.com",
                "username": "user_one",
                "password": "secret123",
                "confirm_password": "secret123",
            },
        )
        assert dup_user.status_code == 409

        # Wrong password rejected
        bad_login = client.post(
            "/api/auth/login",
            json={"email": "one@example.com", "password": "wrong"},
        )
        assert bad_login.status_code == 401

        # Login with username also works
        l1 = client.post(
            "/api/auth/login",
            json={"email": "user_one", "password": "secret123"},
        )
        assert l1.status_code == 200
        token_a = l1.json()["access_token"]
        headers_a = {"Authorization": f"Bearer {token_a}"}

        me_a = client.get("/api/auth/me", headers=headers_a)
        assert me_a.status_code == 200
        assert me_a.json()["email"] == "one@example.com"
        assert me_a.json()["username"] == "user_one"

        # Register + Login User B
        assert (
            client.post(
                "/api/auth/register",
                json={
                    "name": "User Two",
                    "email": "two@example.com",
                    "username": "user_two",
                    "password": "secret456",
                    "confirm_password": "secret456",
                },
            ).status_code
            == 201
        )
        l2 = client.post(
            "/api/auth/login",
            json={"email": "two@example.com", "password": "secret456"},
        )
        token_b = l2.json()["access_token"]
        headers_b = {"Authorization": f"Bearer {token_b}"}

        # User A creates a task
        task_resp = client.post(
            "/api/research",
            json={"question": "Compare Python versions"},
            headers=headers_a,
        )
        assert task_resp.status_code == 202
        task_id_a = task_resp.json()["task_id"]

        # User A sees 1 item; User B sees 0 items and cannot read/delete User A's task
        assert len(client.get("/api/research", headers=headers_a).json()) == 1
        assert len(client.get("/api/research", headers=headers_b).json()) == 0
        assert client.get(f"/api/research/{task_id_a}", headers=headers_b).status_code == 404
        assert client.delete(f"/api/research/{task_id_a}", headers=headers_b).status_code == 404


def test_legacy_unowned_history_is_cleared_on_init(tmp_path):
    db_path = tmp_path / "legacy.db"
    conn = sqlite3.connect(str(db_path))
    conn.execute(
        "CREATE TABLE research_tasks (task_id TEXT PRIMARY KEY, question TEXT, status TEXT, created_at TEXT, updated_at TEXT, payload_json TEXT)"
    )
    conn.execute(
        "INSERT INTO research_tasks VALUES ('old1', 'Old unowned question', 'completed', '2026-01-01', '2026-01-01', '{}')"
    )
    conn.commit()
    conn.close()

    storage = ResearchStorage(db_path)
    storage.init_db()

    conn = sqlite3.connect(str(db_path))
    cols = {row[1] for row in conn.execute("PRAGMA table_info(research_tasks)").fetchall()}
    count = conn.execute("SELECT COUNT(*) FROM research_tasks").fetchone()[0]
    conn.close()
    assert "user_id" in cols
    assert count == 0


def test_normalize_postgres_url_for_render():
    external = "postgres://user:pass@dpg-123-a.oregon-postgres.render.com/webtrace"
    assert (
        normalize_postgres_url(external)
        == "postgresql://user:pass@dpg-123-a.oregon-postgres.render.com/webtrace?sslmode=require"
    )
    internal = "postgres://user:pass@dpg-123-a/webtrace"
    assert normalize_postgres_url(internal) == "postgresql://user:pass@dpg-123-a/webtrace"
    explicit = "postgresql://user:pass@dpg-123-a.oregon-postgres.render.com/webtrace?sslmode=verify-full"
    assert normalize_postgres_url(explicit) == explicit


def test_storage_postgres_mode_rewrites_placeholders():
    recorded = []

    class FakeCursor:
        def __init__(self, rows=None):
            self._rows = rows or []
            self.rowcount = 1

        def fetchall(self):
            return self._rows

        def fetchone(self):
            return self._rows[0] if self._rows else None

    class FakePgConn:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_val, exc_tb):
            return False

        def close(self):
            pass

        def execute(self, sql, params=()):
            recorded.append((sql, params))
            if "information_schema.columns" in sql:
                return FakeCursor([])
            if "FROM users WHERE email" in sql:
                return FakeCursor(
                    [
                        {
                            "user_id": "u1",
                            "name": "Ada",
                            "email": "ada@example.com",
                            "username": "ada",
                            "password_hash": "hash",
                            "created_at": "2026-11-30T00:00:00+00:00",
                        }
                    ]
                )
            return FakeCursor([])

    storage = ResearchStorage(database_url="postgres://u:p@dpg-1-a.oregon-postgres.render.com/db")
    storage._connect = lambda: FakePgConn()

    storage.init_db()
    storage.create_user(
        user_id="u1",
        name="Ada",
        email="ada@example.com",
        username="ada",
        password_hash="hash",
        created_at=datetime(2026, 11, 30, tzinfo=timezone.utc),
    )
    user = storage.get_user_by_email("ADA@example.com")

    assert user is not None
    assert user["username"] == "ada"
    assert any("information_schema.columns" in sql and "%s" in sql for sql, _ in recorded)
    assert any("INSERT INTO users" in sql and "%s" in sql and "?" not in sql for sql, _ in recorded)
