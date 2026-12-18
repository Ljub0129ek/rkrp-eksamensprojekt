import logging
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from prometheus_client import Counter

from api.config import get_settings
from api.deps import Services, get_services, lav_assessor
from api.schemas import (
    DisruptionAssessedIn,
    DisruptionResultOut,
    JourneyOut,
    JourneyRegisteredIn,
    NotificationOut,
    TransferOut,
)
from api.security import kraev_noegle
from application.use_cases import CompleteJourney, HandleDisruption, RegisterJourney
from domain.journey_watch import JourneyNotActive
from domain.values import ThreatThreshold
from infrastructure.acl import disruption_fra_assessed, watch_fra_registered

log = logging.getLogger("api")

# alle ruter kræver API-nøgle (både POST og GET)
router = APIRouter(dependencies=[Depends(kraev_noegle)])

VARSLER_SENDT = Counter("notifications_sent_total", "Udsendte varsler")
FORSTYRRELSER_FILTRERET = Counter("disruptions_filtered_total", "Filtrerede vurderinger")


def _journey_out(watch) -> JourneyOut:
    return JourneyOut(
        journey_id=watch.journey_id,
        status=watch.status,
        transfers=[TransferOut(transfer_id=t.transfer_id, from_line=t.from_line.line_id,
                               to_line=t.to_line.line_id, buffer_minutes=t.buffer_minutes)
                   for t in watch.transfers])


@router.post("/journeys", status_code=201, response_model=JourneyOut)
def register_journey(body: JourneyRegisteredIn, s: Annotated[Services, Depends(get_services)]):
    # JourneyRegistered fra Journey Context
    if s.repo.get(body.trip_ref) is not None:
        raise HTTPException(status_code=409, detail="Rejsen findes allerede")
    watch = watch_fra_registered(body.model_dump())
    RegisterJourney(s.repo, s.read_model).execute(watch)
    s.commit()
    return _journey_out(watch)


@router.get("/journeys/{journey_id}", response_model=JourneyOut)
def get_journey(journey_id: str, s: Annotated[Services, Depends(get_services)]):
    watch = s.repo.get(journey_id)
    if watch is None:
        raise HTTPException(status_code=404, detail="Rejsen findes ikke")
    return _journey_out(watch)


@router.post("/journeys/{journey_id}/complete", response_model=JourneyOut)
def complete_journey(journey_id: str, s: Annotated[Services, Depends(get_services)]):
    # JourneyCompleted
    if not CompleteJourney(s.repo, s.read_model).execute(journey_id):
        raise HTTPException(status_code=404, detail="Rejsen findes ikke")
    s.commit()
    return _journey_out(s.repo.get(journey_id))


@router.get("/journeys/{journey_id}/notifications", response_model=list[NotificationOut])
def get_notifications(journey_id: str, s: Annotated[Services, Depends(get_services)]):
    watch = s.repo.get(journey_id)
    if watch is None:
        raise HTTPException(status_code=404, detail="Rejsen findes ikke")
    return [NotificationOut(notification_id=n.notification_id, transfer_id=n.transfer_id,
                            line=n.line.line_id, cause=n.cause.text,
                            dispatched_at=n.dispatched_at.isoformat())
            for n in watch.notifications]


@router.post("/disruptions", status_code=202, response_model=DisruptionResultOut)
def receive_disruption(body: DisruptionAssessedIn, s: Annotated[Services, Depends(get_services)]):
    # DisruptionAssessed fra Transit Operations
    # 202: vi har modtaget den. I MVP'en bliver den vurderet med det samme
    disruption = disruption_fra_assessed(body.model_dump())
    handler = HandleDisruption(s.repo, s.read_model, s.recorder, s.sender,
                               lav_assessor(get_settings()), ThreatThreshold())
    try:
        resultat = handler.execute(disruption)
    except JourneyNotActive:
        s.rollback()
        raise HTTPException(status_code=409, detail="Rejsen er ikke aktiv") from None
    s.commit()
    VARSLER_SENDT.inc(resultat["notified"])
    FORSTYRRELSER_FILTRERET.inc(resultat["filtered"])
    return resultat
