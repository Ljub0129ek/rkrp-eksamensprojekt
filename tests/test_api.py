import pytest
from fastapi.testclient import TestClient

from api.audit import InMemoryAudit
from api.deps import Services, get_services
from api.main import app
from api.security import RateLimiter
from infrastructure.inmemory import (
    InMemoryActiveJourneyReadModel,
    InMemoryImpactRecorder,
    InMemoryJourneyWatchRepository,
    RecordingNotificationSender,
)

NOEGLE = {"X-API-Key": "hemmelig-testnoegle"}


@pytest.fixture
def klient(monkeypatch):
    monkeypatch.setenv("API_KEYS", "testklient:hemmelig-testnoegle")
    repo = InMemoryJourneyWatchRepository()
    rm = InMemoryActiveJourneyReadModel()
    services = Services(repo, rm, InMemoryImpactRecorder(), RecordingNotificationSender(),
                        lambda: None, lambda: None)
    app.dependency_overrides[get_services] = lambda: services
    app.state.audit = InMemoryAudit()
    app.state.limiter = RateLimiter(100)
    yield TestClient(app)
    app.dependency_overrides.clear()


REJSE = {"trip_ref": "rejse-1", "connections": [
    {"from_route": "TOG-A", "to_route": "BUS-5A", "wait_seconds": 360}]}
FORSINKELSE = {"incident_id": "i1", "route": "TOG-A", "status": "DELAYED", "delay_seconds": 600}


def test_alle_ruter_kraever_noegle(klient):
    assert klient.post("/journeys", json=REJSE).status_code == 401
    assert klient.post("/disruptions", json=FORSINKELSE).status_code == 401
    assert klient.get("/journeys/rejse-1").status_code == 401
    assert klient.get("/journeys/rejse-1/notifications").status_code == 401


def test_forkert_noegle_giver_401(klient):
    svar = klient.get("/journeys/rejse-1", headers={"X-API-Key": "forkert"})
    assert svar.status_code == 401


def test_uden_konfigurerede_noegler_afvises_alt(klient, monkeypatch):
    monkeypatch.setenv("API_KEYS", "")
    assert klient.get("/journeys/x", headers=NOEGLE).status_code == 401


def test_opret_rejse_giver_201(klient):
    svar = klient.post("/journeys", json=REJSE, headers=NOEGLE)
    assert svar.status_code == 201
    assert svar.json()["transfers"][0]["buffer_minutes"] == 6


def test_samme_rejse_to_gange_giver_409(klient):
    klient.post("/journeys", json=REJSE, headers=NOEGLE)
    assert klient.post("/journeys", json=REJSE, headers=NOEGLE).status_code == 409


def test_lokation_i_rejse_afvises(klient):
    # privacy by design: ukendte felter som gps afvises
    krop = {**REJSE, "gps": [55.6, 12.5]}
    assert klient.post("/journeys", json=krop, headers=NOEGLE).status_code == 422


def test_ugyldigt_id_afvises(klient):
    krop = {**REJSE, "trip_ref": "'; DROP TABLE x;--"}
    assert klient.post("/journeys", json=krop, headers=NOEGLE).status_code == 422


def test_ugyldig_status_afvises(klient):
    krop = {**FORSINKELSE, "status": "MYSTERY"}
    assert klient.post("/disruptions", json=krop, headers=NOEGLE).status_code == 422


def test_forstyrrelse_giver_202_og_varsel(klient):
    klient.post("/journeys", json=REJSE, headers=NOEGLE)
    svar = klient.post("/disruptions", json=FORSINKELSE, headers=NOEGLE)
    assert svar.status_code == 202
    assert svar.json()["notified"] == 1
    varsler = klient.get("/journeys/rejse-1/notifications", headers=NOEGLE).json()
    assert len(varsler) == 1
    assert "10 min" in varsler[0]["cause"]


def test_samme_forstyrrelse_to_gange_giver_ét_varsel(klient):
    klient.post("/journeys", json=REJSE, headers=NOEGLE)
    klient.post("/disruptions", json=FORSINKELSE, headers=NOEGLE)
    andet = klient.post("/disruptions", json=FORSINKELSE, headers=NOEGLE).json()
    assert andet["notified"] == 0
    assert len(klient.get("/journeys/rejse-1/notifications", headers=NOEGLE).json()) == 1


def test_lille_forsinkelse_giver_ingen_varsel(klient):
    klient.post("/journeys", json=REJSE, headers=NOEGLE)
    lille = {**FORSINKELSE, "incident_id": "i2", "delay_seconds": 60}
    svar = klient.post("/disruptions", json=lille, headers=NOEGLE).json()
    assert svar["notified"] == 0
    assert svar["filtered"] == 1


def test_ukendt_rejse_giver_404(klient):
    assert klient.get("/journeys/findes-ikke", headers=NOEGLE).status_code == 404
    assert klient.post("/journeys/findes-ikke/complete", headers=NOEGLE).status_code == 404


def test_afslut_rejse(klient):
    klient.post("/journeys", json=REJSE, headers=NOEGLE)
    svar = klient.post("/journeys/rejse-1/complete", headers=NOEGLE)
    assert svar.status_code == 200
    assert svar.json()["status"] == "completed"
    # afsluttet rejse får ikke flere varsler
    assert klient.post("/disruptions", json=FORSINKELSE, headers=NOEGLE).json()["notified"] == 0


def test_rate_limiting_giver_429(klient):
    app.state.limiter = RateLimiter(2)
    koder = [klient.get("/journeys/x", headers=NOEGLE).status_code for _ in range(3)]
    assert koder == [404, 404, 429]


def test_audit_log_gemmer_kald_men_aldrig_noeglen(klient):
    klient.post("/journeys", json=REJSE, headers=NOEGLE)
    klient.get("/journeys/rejse-1")  # uden nøgle
    raekker = app.state.audit.raekker
    assert ("testklient", "POST", "/journeys", 201) in raekker
    assert ("anonymous", "GET", "/journeys/rejse-1", 401) in raekker
    assert "hemmelig-testnoegle" not in str(raekker)


def test_uventet_fejl_afslører_ikke_detaljer(klient):
    def kaster():
        raise RuntimeError("intern fejl med hemmeligt navn")
    app.dependency_overrides[get_services] = kaster
    svar = TestClient(app, raise_server_exceptions=False).get("/journeys/x", headers=NOEGLE)
    assert svar.status_code == 500
    assert "hemmeligt" not in svar.text


def test_health_kraever_ikke_noegle(klient):
    assert klient.get("/health").status_code == 200
