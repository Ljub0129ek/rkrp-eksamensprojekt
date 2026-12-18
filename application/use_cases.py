import uuid
from datetime import datetime

from application.ports import ActiveJourneyReadModel, ImpactRecorder
from domain.assessor import TransferThreatAssessor
from domain.events import (
    ImpactNotificationDispatched,
    NotificationWarranted,
    TransferImpactEvaluated,
)
from domain.journey_watch import JourneyWatch
from domain.ports import JourneyWatchRepository, NotificationSender
from domain.values import Cause, Disruption, ThreatThreshold


def _linjer_i_rejsen(watch: JourneyWatch) -> list[str]:
    ids = []
    for transfer in watch.transfers:
        for linje in (transfer.from_line.line_id, transfer.to_line.line_id):
            if linje not in ids:
                ids.append(linje)
    return ids


class RegisterJourney:
    # reagerer på JourneyRegistered
    def __init__(self, repo: JourneyWatchRepository, read_model: ActiveJourneyReadModel):
        self.repo = repo
        self.read_model = read_model

    def execute(self, watch: JourneyWatch) -> None:
        self.repo.save(watch)
        self.read_model.add(watch.journey_id, _linjer_i_rejsen(watch))


class CompleteJourney:
    # reagerer på JourneyCompleted
    def __init__(self, repo: JourneyWatchRepository, read_model: ActiveJourneyReadModel):
        self.repo = repo
        self.read_model = read_model

    def execute(self, journey_id: str) -> bool:
        watch = self.repo.get(journey_id)
        if watch is None:
            return False
        watch.complete()
        self.repo.save(watch)
        self.read_model.remove(journey_id)
        return True


class HandleDisruption:
    """Policy: når en forstyrrelse er vurderet, find de berørte rejser og vurder dem."""

    def __init__(self, repo: JourneyWatchRepository, read_model: ActiveJourneyReadModel,
                 recorder: ImpactRecorder, sender: NotificationSender,
                 assessor: TransferThreatAssessor, threshold: ThreatThreshold,
                 now=datetime.now, new_id=lambda: str(uuid.uuid4())):
        self.repo = repo
        self.read_model = read_model
        self.recorder = recorder
        self.sender = sender
        self.assessor = assessor
        self.threshold = threshold
        self.now = now
        self.new_id = new_id

    def execute(self, disruption: Disruption) -> dict:
        self.recorder.save_disruption(disruption)
        resultat = {"journeys_checked": 0, "notified": 0, "filtered": 0}

        for journey_id in self.read_model.journeys_on_line(disruption.line.line_id):
            watch = self.repo.get(journey_id)
            if watch is None or watch.status != "active":
                continue
            resultat["journeys_checked"] += 1

            alle_events = []
            for event in watch.evaluate_impact(disruption, self.assessor, self.threshold):
                alle_events.append(event)
                if isinstance(event, TransferImpactEvaluated):
                    self.recorder.save_evaluation(journey_id, event.evaluation)
                elif isinstance(event, NotificationWarranted):
                    sendt = watch.dispatch_notification(
                        event.evaluation, self._cause(disruption), self.new_id(), self.now())
                    alle_events.append(sendt)
                    self._send(watch, sendt)
                    resultat["notified"] += 1
                else:
                    resultat["filtered"] += 1

            self.repo.save(watch)
            self.recorder.save_events(alle_events)
        return resultat

    def _send(self, watch: JourneyWatch, event: ImpactNotificationDispatched) -> None:
        notification = next(n for n in watch.notifications if n.notification_id == event.notification_id)
        self.sender.send(notification)

    def _cause(self, disruption: Disruption) -> Cause:
        linje = disruption.line.line_id
        if disruption.kind == "cancellation":
            return Cause("cancellation", f"Linje {linje} er aflyst")
        return Cause("delay", f"Linje {linje} er {disruption.delay_minutes} min. forsinket")
