from dataclasses import dataclass

from domain.values import Cause, ImpactEvaluation


@dataclass(frozen=True)
class TransferImpactEvaluated:
    journey_id: str
    evaluation: ImpactEvaluation


@dataclass(frozen=True)
class NotificationWarranted:
    journey_id: str
    evaluation: ImpactEvaluation


@dataclass(frozen=True)
class DisruptionFilteredOut:
    journey_id: str
    transfer_id: str
    disruption_id: str
    # "not_threatened" eller "already_notified"
    reason: str


@dataclass(frozen=True)
class ImpactNotificationDispatched:
    journey_id: str
    notification_id: str
    transfer_id: str
    disruption_id: str
    line_id: str
    cause: Cause
