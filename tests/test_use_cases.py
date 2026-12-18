from datetime import datetime
from itertools import count

import pytest

from application.use_cases import CompleteJourney, HandleDisruption, RegisterJourney
from domain.assessor import TransferThreatAssessor
from domain.events import ImpactNotificationDispatched
from domain.journey_watch import JourneyWatch, Transfer
from domain.values import Disruption, Line, ThreatThreshold
from infrastructure.inmemory import (
    InMemoryActiveJourneyReadModel,
    InMemoryImpactRecorder,
    InMemoryJourneyWatchRepository,
    RecordingNotificationSender,
)

tog = Line("TOG-A")
bus = Line("BUS-5A")
metro = Line("METRO")


@pytest.fixture
def system():
    repo = InMemoryJourneyWatchRepository()
    rm = InMemoryActiveJourneyReadModel()
    rec = InMemoryImpactRecorder()
    sender = RecordingNotificationSender()
    tæller = count(1)
    handle = HandleDisruption(repo, rm, rec, sender, TransferThreatAssessor(), ThreatThreshold(3),
                              now=lambda: datetime(2026, 12, 18, 8, 0), new_id=lambda: f"n{next(tæller)}")
    return repo, rm, rec, sender, handle


def registrer(repo, rm, journey_id, fra, til, buffer):
    watch = JourneyWatch(journey_id, [Transfer(journey_id + "-t1", fra, til, buffer)])
    RegisterJourney(repo, rm).execute(watch)


def test_kun_berort_pendler_faar_varsel(system):
    repo, rm, _rec, sender, handle = system
    registrer(repo, rm, "pendler-1", tog, bus, 6)
    registrer(repo, rm, "pendler-2", metro, bus, 6)
    resultat = handle.execute(Disruption("d1", tog, "delay", 10))
    assert resultat["notified"] == 1
    assert [n.transfer_id for n in sender.sent] == ["pendler-1-t1"]


def test_lille_forsinkelse_giver_ingen_varsel(system):
    repo, rm, _rec, sender, handle = system
    registrer(repo, rm, "pendler-1", tog, bus, 6)
    resultat = handle.execute(Disruption("d1", tog, "delay", 1))
    assert resultat["notified"] == 0
    assert resultat["filtered"] == 1
    assert sender.sent == []


def test_samme_forstyrrelse_to_gange_giver_kun_ét_varsel(system):
    repo, rm, _rec, sender, handle = system
    registrer(repo, rm, "pendler-1", tog, bus, 6)
    d = Disruption("d1", tog, "delay", 10)
    handle.execute(d)
    handle.execute(d)
    assert len(sender.sent) == 1


def test_afsluttet_rejse_faar_intet(system):
    repo, rm, _rec, sender, handle = system
    registrer(repo, rm, "pendler-1", tog, bus, 6)
    assert CompleteJourney(repo, rm).execute("pendler-1") is True
    handle.execute(Disruption("d1", tog, "delay", 10))
    assert sender.sent == []


def test_afslut_ukendt_rejse_giver_false(system):
    repo, rm, *_ = system
    assert CompleteJourney(repo, rm).execute("findes-ikke") is False


def test_events_og_vurderinger_bliver_gemt(system):
    repo, rm, rec, _sender, handle = system
    registrer(repo, rm, "pendler-1", tog, bus, 6)
    handle.execute(Disruption("d1", tog, "cancellation"))
    assert len(rec.disruptions) == 1
    assert len(rec.evaluations) == 1
    assert any(isinstance(e, ImpactNotificationDispatched) for e in rec.events)


def test_aarsag_staar_i_varslet(system):
    repo, rm, _rec, sender, handle = system
    registrer(repo, rm, "pendler-1", tog, bus, 6)
    handle.execute(Disruption("d1", tog, "delay", 10))
    assert "10 min" in sender.sent[0].cause.text
