import logging
import os

os.environ.setdefault("APP_ENV", "test")

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

import app.main


class _FakeConn:
    def execute(self, statement):
        return None

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class _FakeEngine:
    def __init__(self, fail_times):
        self.fail_times = fail_times
        self.calls = 0

    def connect(self):
        self.calls += 1
        if self.calls <= self.fail_times:
            raise OperationalError(
                "SELECT 1",
                {},
                Exception('could not translate host name "db" to address: Name or service not known'),
            )
        return _FakeConn()


def test_health_ready_returns_503_after_three_db_failures(monkeypatch, caplog):
    fake_engine = _FakeEngine(fail_times=3)
    sleeps = []
    monkeypatch.setattr(app.main, "engine", fake_engine)
    monkeypatch.setattr(app.main.time, "sleep", sleeps.append)

    client = TestClient(app.main.app)
    with caplog.at_level(logging.WARNING, logger="app.main"):
        response = client.get("/health/ready")

    assert response.status_code == 503
    assert response.json() == {"status": "unavailable", "database": "down"}
    assert fake_engine.calls == 3
    assert sleeps == [0.2, 0.5]

    warnings = [r for r in caplog.records if r.levelno == logging.WARNING]
    errors = [r for r in caplog.records if r.levelno >= logging.ERROR]
    assert len(warnings) == 1
    assert not errors
    assert warnings[0].exc_info is None
    assert "OperationalError" in warnings[0].getMessage()
    assert 'could not translate host name "db"' in warnings[0].getMessage()
    assert "\n" not in warnings[0].getMessage()


def test_health_ready_recovers_on_retry(monkeypatch, caplog):
    fake_engine = _FakeEngine(fail_times=1)
    sleeps = []
    monkeypatch.setattr(app.main, "engine", fake_engine)
    monkeypatch.setattr(app.main.time, "sleep", sleeps.append)

    client = TestClient(app.main.app)
    with caplog.at_level(logging.WARNING, logger="app.main"):
        response = client.get("/health/ready")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}
    assert fake_engine.calls == 2
    assert sleeps == [0.2]
    assert not caplog.records
