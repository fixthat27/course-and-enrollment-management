import pytest


@pytest.fixture(autouse=True)
def isolate_deadline_worker(monkeypatch):
    """TestClient lifespan must never schedule database writes against a developer DB."""
    monkeypatch.setattr("app.modules.registration.confirmation.worker.process_deadlines", lambda: None)
