from datetime import datetime

import pytest

from domain.assessor import TransferThreatAssessor
from domain.events import (
    DisruptionFilteredOut,
    ImpactNotificationDispatched,
    NotificationWarranted,
    TransferImpactEvaluated,
)
from domain.journey_watch import (
    DuplicateNotification,
    JourneyNotActive,
    JourneyWatch,
    Transfer,
)
from domain.values import Cause, Disruption, Line, ThreatThreshold

tog = Line("TOG-A")
bus = Line("BUS-5A")
assessor = TransferThreatAssessor()
graense = ThreatThreshold(3)
nu = datetime(2026, 12, 18, 8, 0)


def ny_watch():
    return JourneyWatch("rejse-1", [Transfer("t1", tog, bus, 6)])


def typer(events):
    return [type(e) for e in events]


def test_truet_skift_giver_varsel_berettiget():
    watch = ny_watch()
    events = watch.evaluate_impact(Disruption("d1", tog, "delay", 10), assessor, graense)
    assert typer(events) == [TransferImpactEvaluated, NotificationWarranted]


def test_ikke_truet_skift_bliver_filtreret():
    watch = ny_watch()
    events = watch.evaluate_impact(Disruption("d2", tog, "delay", 1), assessor, graense)
    assert typer(events) == [TransferImpactEvaluated, DisruptionFilteredOut]
    assert events[1].reason == "not_threatened"


def test_dispatch_gemmer_varsel_og_giver_event():
    watch = ny_watch()
    events = watch.evaluate_impact(Disruption("d1", tog, "delay", 10), assessor, graense)
    cause = Cause("delay", "Toget er 10 min forsinket")
    event = watch.dispatch_notification(events[1].evaluation, cause, "n1", nu)
    assert isinstance(event, ImpactNotificationDispatched)
    assert len(watch.notifications) == 1
    assert watch.notifications[0].cause == cause


def test_samme_forstyrrelse_varsles_ikke_to_gange():
    watch = ny_watch()
    forstyrrelse = Disruption("d1", tog, "delay", 10)
    evaluation = watch.evaluate_impact(forstyrrelse, assessor, graense)[1].evaluation
    watch.dispatch_notification(evaluation, Cause("delay", "x"), "n1", nu)

    # nu skal den næste vurdering filtreres
    events = watch.evaluate_impact(forstyrrelse, assessor, graense)
    assert isinstance(events[-1], DisruptionFilteredOut)
    assert events[-1].reason == "already_notified"


def test_dispatch_to_gange_giver_fejl():
    watch = ny_watch()
    evaluation = watch.evaluate_impact(Disruption("d1", tog, "delay", 10), assessor, graense)[1].evaluation
    watch.dispatch_notification(evaluation, Cause("delay", "x"), "n1", nu)
    with pytest.raises(DuplicateNotification):
        watch.dispatch_notification(evaluation, Cause("delay", "x"), "n2", nu)


def test_ny_forstyrrelse_paa_samme_skift_kan_varsles():
    watch = ny_watch()
    e1 = watch.evaluate_impact(Disruption("d1", tog, "delay", 10), assessor, graense)[1].evaluation
    watch.dispatch_notification(e1, Cause("delay", "x"), "n1", nu)
    events = watch.evaluate_impact(Disruption("d9", tog, "cancellation"), assessor, graense)
    assert isinstance(events[-1], NotificationWarranted)


def test_afsluttet_rejse_kan_ikke_vurderes():
    watch = ny_watch()
    watch.complete()
    with pytest.raises(JourneyNotActive):
        watch.evaluate_impact(Disruption("d1", tog, "delay", 10), assessor, graense)


def test_rejse_uden_skift_er_ikke_tilladt():
    with pytest.raises(ValueError):
        JourneyWatch("rejse-2", [])


def test_hvert_skift_vurderes_for_sig():
    watch = JourneyWatch("rejse-3", [Transfer("t1", tog, bus, 6), Transfer("t2", bus, Line("METRO"), 10)])
    events = watch.evaluate_impact(Disruption("d1", bus, "delay", 9), assessor, graense)
    # t1: forsinkelse på bus er til-linje, ikke truet. t2: 10-9=1 < 3, truet
    assert isinstance(events[1], DisruptionFilteredOut)
    assert isinstance(events[-1], NotificationWarranted)
