from domain.assessor import TransferThreatAssessor
from domain.journey_watch import Transfer
from domain.values import Disruption, Line, ThreatThreshold

tog = Line("TOG-A")
bus = Line("BUS-5A")
andet = Line("BUS-9")
skift = Transfer("t1", tog, bus, buffer_minutes=6)
graense = ThreatThreshold(min_buffer_minutes=3)
assessor = TransferThreatAssessor()


def vurder(disruption):
    return assessor.assess(skift, disruption, graense).threatened


def test_stor_forsinkelse_paa_fra_linje_truer_skiftet():
    assert vurder(Disruption("d1", tog, "delay", 5)) is True


def test_lille_forsinkelse_truer_ikke():
    assert vurder(Disruption("d2", tog, "delay", 2)) is False


def test_praecis_paa_graensen_truer_ikke():
    # 6 - 3 = 3 minutter tilbage, det er ikke under grænsen
    assert vurder(Disruption("d3", tog, "delay", 3)) is False


def test_forsinkelse_paa_til_linje_truer_ikke():
    assert vurder(Disruption("d4", bus, "delay", 20)) is False


def test_forsinkelse_paa_anden_linje_truer_ikke():
    assert vurder(Disruption("d5", andet, "delay", 20)) is False


def test_aflysning_af_fra_linje_truer():
    assert vurder(Disruption("d6", tog, "cancellation")) is True


def test_aflysning_af_til_linje_truer():
    assert vurder(Disruption("d7", bus, "cancellation")) is True


def test_aflysning_af_anden_linje_truer_ikke():
    assert vurder(Disruption("d8", andet, "cancellation")) is False
