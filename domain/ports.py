from abc import ABC, abstractmethod

from domain.journey_watch import ImpactNotification, JourneyWatch


class JourneyWatchRepository(ABC):
    # port til at gemme og hente JourneyWatch
    @abstractmethod
    def get(self, journey_id: str) -> JourneyWatch | None: ...

    @abstractmethod
    def save(self, watch: JourneyWatch) -> None: ...


class NotificationSender(ABC):
    # port til at sende varslet ud
    @abstractmethod
    def send(self, notification: ImpactNotification) -> None: ...


class ThreatPredictor(ABC):
    # port til modellen, der giver sandsynlighed for at et skift bliver misset
    # returnerer None, hvis den ikke kan svare. Så bruger vi kun reglen
    @abstractmethod
    def miss_probability(self, transfer, disruption) -> float | None: ...
