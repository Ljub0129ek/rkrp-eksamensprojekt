from dataclasses import dataclass
from datetime import datetime

from domain.assessor import TransferThreatAssessor
from domain.events import (
    DisruptionFilteredOut,
    ImpactNotificationDispatched,
    NotificationWarranted,
    TransferImpactEvaluated,
)
from domain.values import Cause, Disruption, ImpactEvaluation, Line, ThreatThreshold


class DuplicateNotification(Exception):
    # samme forstyrrelse må ikke varsles to gange for samme skift
    pass


class JourneyNotActive(Exception):
    pass


@dataclass(frozen=True)
class Transfer:
    # et skift mellem to linjer på en rejse
    transfer_id: str
    from_line: Line
    to_line: Line
    buffer_minutes: int


@dataclass(frozen=True)
class ImpactNotification:
    notification_id: str
    transfer_id: str
    disruption_id: str
    line: Line
    cause: Cause
    dispatched_at: datetime


class JourneyWatch:
    """Aggregate root. Overvåger én aktiv rejse.

    Den bestemmer om der skal sendes varsel og passer på at samme
    forstyrrelse ikke varsles to gange for samme skift.
    """

    def __init__(self, journey_id: str, transfers: list[Transfer],
                 notifications: list[ImpactNotification] | None = None,
                 status: str = "active"):
        if not transfers:
            raise ValueError("en rejse skal have mindst ét skift")
        self.journey_id = journey_id
        self.transfers = list(transfers)
        self.notifications = list(notifications or [])
        self.status = status

    def evaluate_impact(self, disruption: Disruption, assessor: TransferThreatAssessor,
                        threshold: ThreatThreshold) -> list:
        if self.status != "active":
            raise JourneyNotActive(self.journey_id)

        events = []
        for transfer in self.transfers:
            evaluation = assessor.assess(transfer, disruption, threshold)
            events.append(TransferImpactEvaluated(self.journey_id, evaluation))

            if not evaluation.threatened:
                events.append(DisruptionFilteredOut(
                    self.journey_id, transfer.transfer_id, disruption.disruption_id, "not_threatened"))
            elif self._already_notified(transfer.transfer_id, disruption.disruption_id):
                events.append(DisruptionFilteredOut(
                    self.journey_id, transfer.transfer_id, disruption.disruption_id, "already_notified"))
            else:
                events.append(NotificationWarranted(self.journey_id, evaluation))
        return events

    def dispatch_notification(self, evaluation: ImpactEvaluation, cause: Cause,
                              notification_id: str, now: datetime) -> ImpactNotificationDispatched:
        # selve dublet-reglen (invarianten)
        if self._already_notified(evaluation.transfer_id, evaluation.disruption_id):
            raise DuplicateNotification(evaluation.transfer_id)

        transfer = self._find_transfer(evaluation.transfer_id)
        notification = ImpactNotification(
            notification_id=notification_id,
            transfer_id=transfer.transfer_id,
            disruption_id=evaluation.disruption_id,
            line=transfer.from_line,
            cause=cause,
            dispatched_at=now,
        )
        self.notifications.append(notification)
        return ImpactNotificationDispatched(
            self.journey_id, notification_id, transfer.transfer_id,
            evaluation.disruption_id, transfer.from_line.line_id, cause)

    def complete(self):
        self.status = "completed"

    def _already_notified(self, transfer_id: str, disruption_id: str) -> bool:
        return any(n.transfer_id == transfer_id and n.disruption_id == disruption_id
                   for n in self.notifications)

    def _find_transfer(self, transfer_id: str) -> Transfer:
        for transfer in self.transfers:
            if transfer.transfer_id == transfer_id:
                return transfer
        raise ValueError("ukendt skift: " + transfer_id)
