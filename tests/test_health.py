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


def test_metrics_viser_svartid_og_antal_kald():
    from fastapi.testclient import TestClient

    from api.main import app

    klient = TestClient(app)
    klient.get("/health")
    tekst = klient.get("/metrics").text
    assert "http_requests_total" in tekst
    assert "http_request_seconds" in tekst
