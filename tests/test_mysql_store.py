# Integrationstests mod en rigtig database.
# De kører kun, når DB_INTEGRATION=1 er sat (i CI og lokalt med en database).
import os
from datetime import datetime

import pytest

from api.config import get_settings

pytestmark = pytest.mark.skipif(os.getenv("DB_INTEGRATION") != "1",
                                reason="kræver en MySQL-database (DB_INTEGRATION=1)")

from application.use_cases import CompleteJourney, HandleDisruption, RegisterJourney
from domain.assessor import TransferThreatAssessor
from domain.journey_watch import JourneyWatch, Transfer
from domain.values import Disruption, Line, ThreatThreshold
from infrastructure.log_sender import LogNotificationSender
from infrastructure.mysql import MySqlStore, connect

TABELLER = ["audit_log", "domain_event", "impact_notification", "impact_evaluation",
            "disruption", "active_journey_line", "transfer", "journey_watch"]


@pytest.fixture
def conn():
    forbindelse = connect(get_settings())
    with forbindelse.cursor() as cur:
        cur.execute("SET FOREIGN_KEY_CHECKS=0")
        for tabel in TABELLER:
            cur.execute(f"TRUNCATE TABLE {tabel}")
        cur.execute("SET FOREIGN_KEY_CHECKS=1")
    forbindelse.commit()
    yield forbindelse
    forbindelse.close()


def lav_handler(conn):
    store = MySqlStore(conn)
    return store, HandleDisruption(store, store, store, LogNotificationSender(),
                                   TransferThreatAssessor(), ThreatThreshold(3),
                                   now=lambda: datetime(2026, 12, 18, 8, 0))


def test_rejse_bliver_gemt_og_kan_hentes(conn):
    store = MySqlStore(conn)
    watch = JourneyWatch("r1", [Transfer("r1-t1", Line("TOG-A"), Line("BUS-5A"), 6)])
    RegisterJourney(store, store).execute(watch)
    conn.commit()
    hentet = store.get("r1")
    assert hentet.transfers[0].buffer_minutes == 6
    assert store.journeys_on_line("TOG-A") == ["r1"]
    assert store.get("findes-ikke") is None


def test_varsel_gemmes_med_aarsagskaede(conn):
    store, handle = lav_handler(conn)
    RegisterJourney(store, store).execute(
        JourneyWatch("r1", [Transfer("r1-t1", Line("TOG-A"), Line("BUS-5A"), 6)]))
    resultat = handle.execute(Disruption("d1", Line("TOG-A"), "delay", 10))
    conn.commit()
    assert resultat["notified"] == 1
    with conn.cursor() as cur:
        cur.execute("SELECT n.cause_text, e.threatened, d.kind FROM impact_notification n "
                    "JOIN impact_evaluation e ON e.transfer_id=n.transfer_id AND e.disruption_id=n.disruption_id "
                    "JOIN disruption d ON d.disruption_id=n.disruption_id")
        raekke = cur.fetchone()
    assert raekke["threatened"] == 1
    assert raekke["kind"] == "delay"
    assert "10 min" in raekke["cause_text"]


def test_dublet_giver_kun_et_varsel_i_databasen(conn):
    store, handle = lav_handler(conn)
    RegisterJourney(store, store).execute(
        JourneyWatch("r1", [Transfer("r1-t1", Line("TOG-A"), Line("BUS-5A"), 6)]))
    d = Disruption("d1", Line("TOG-A"), "delay", 10)
    handle.execute(d)
    handle.execute(d)
    conn.commit()
    with conn.cursor() as cur:
        cur.execute("SELECT COUNT(*) AS antal FROM impact_notification")
        assert cur.fetchone()["antal"] == 1


def test_afsluttet_rejse_fjernes_fra_read_model(conn):
    store = MySqlStore(conn)
    RegisterJourney(store, store).execute(
        JourneyWatch("r1", [Transfer("r1-t1", Line("TOG-A"), Line("BUS-5A"), 6)]))
    CompleteJourney(store, store).execute("r1")
    conn.commit()
    assert store.journeys_on_line("TOG-A") == []
    assert store.get("r1").status == "completed"


def test_events_gemmes_som_json(conn):
    store, handle = lav_handler(conn)
    RegisterJourney(store, store).execute(
        JourneyWatch("r1", [Transfer("r1-t1", Line("TOG-A"), Line("BUS-5A"), 6)]))
    handle.execute(Disruption("d1", Line("TOG-A"), "cancellation"))
    conn.commit()
    with conn.cursor() as cur:
        cur.execute("SELECT event_type FROM domain_event ORDER BY event_id")
        typer = [r["event_type"] for r in cur.fetchall()]
    assert "ImpactNotificationDispatched" in typer
    assert "NotificationWarranted" in typer


def test_syntetiske_data_kan_bruges(conn):
    # kører seed-filen og tjekker, at flere rejseprofiler virker
    sti = os.path.join(os.path.dirname(__file__), "..", "mysql-init", "02_seed.sql")
    with open(sti, encoding="utf-8") as fil:
        indhold = fil.read()
    with conn.cursor() as cur:
        for sql in indhold.split(";"):
            rens = "\n".join(linje for linje in sql.splitlines()
                             if not linje.strip().startswith("--")).strip()
            if rens:
                cur.execute(rens)
    conn.commit()
    _store, handle = lav_handler(conn)
    resultat = handle.execute(Disruption("d1", Line("TOG-A"), "delay", 5))
    conn.commit()
    # pendler-01 (6 min) og pendler-02 (4 min) bruger TOG-A. 6-5=1 og 4-5<0, begge er under 3
    assert resultat["journeys_checked"] == 2
    assert resultat["notified"] == 2
    resultat2 = handle.execute(Disruption("d2", Line("BUS-5A"), "delay", 2))
    # BUS-5A er til-linje for pendler-01 og pendler-05, og fra-linje for pendler-03 (8-2=6, ikke truet)
    assert resultat2["notified"] == 0


def test_sandsynlighed_gemmes_paa_vurderingen(conn):
    from infrastructure.predictor import JsonLogisticPredictor

    store = MySqlStore(conn)
    RegisterJourney(store, store).execute(JourneyWatch("j1", [Transfer("j1-t1", Line("tog"), Line("bus"), 8)]))
    model = JsonLogisticPredictor.from_file("ml/model.json")
    HandleDisruption(store, store, store, LogNotificationSender(),
                     TransferThreatAssessor(model, 0.5), ThreatThreshold(3),
                     now=datetime.now).execute(Disruption("d1", Line("tog"), "delay", 2))
    conn.commit()
    with conn.cursor() as cur:
        cur.execute("SELECT miss_probability FROM impact_evaluation")
        p = cur.fetchone()["miss_probability"]
    assert p is not None and 0 <= p <= 1
