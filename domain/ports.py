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
