import pytest

from infrastructure.acl import disruption_fra_assessed, watch_fra_registered


def test_forsinkelse_oversaettes_fra_sekunder_til_minutter():
    d = disruption_fra_assessed({"incident_id": "i1", "route": "TOG-A", "status": "DELAYED", "delay_seconds": 600})
    assert d.kind == "delay"
    assert d.delay_minutes == 10
    assert d.line.line_id == "TOG-A"


def test_aflysning_oversaettes():
    d = disruption_fra_assessed({"incident_id": "i2", "route": "BUS-5A", "status": "CANCELLED"})
    assert d.kind == "cancellation"
    assert d.delay_minutes == 0


def test_ukendt_status_afvises():
    with pytest.raises(ValueError):
        disruption_fra_assessed({"incident_id": "i3", "route": "X", "status": "MYSTERY"})


def test_registreret_rejse_bliver_til_watch_med_skift():
    raw = {"trip_ref": "rejse-1", "connections": [
        {"from_route": "TOG-A", "to_route": "BUS-5A", "wait_seconds": 360}]}
    watch = watch_fra_registered(raw)
    assert watch.journey_id == "rejse-1"
    assert watch.transfers[0].buffer_minutes == 6
    assert watch.transfers[0].transfer_id == "rejse-1-t1"


def test_ekstra_felter_som_lokation_bliver_ikke_med():
    raw = {"trip_ref": "rejse-2", "gps": [55.6, 12.5], "connections": [
        {"from_route": "A", "to_route": "B", "wait_seconds": 300}]}
    watch = watch_fra_registered(raw)
    assert not hasattr(watch, "gps")
