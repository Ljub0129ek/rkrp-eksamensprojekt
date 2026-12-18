from fastapi.testclient import TestClient

from api.main import app

client = TestClient(app)


def test_health_giver_ok():
    svar = client.get("/health")
    assert svar.status_code == 200
    assert svar.json() == {"status": "ok"}


def test_metrics_virker():
    svar = client.get("/metrics")
    assert svar.status_code == 200
