from abc import ABC, abstractmethod

from domain.values import Disruption, ImpactEvaluation


class ActiveJourneyReadModel(ABC):
    # read model: hvilke aktive rejser bruger en linje
    @abstractmethod
    def add(self, journey_id: str, line_ids: list[str]) -> None: ...

    @abstractmethod
    def remove(self, journey_id: str) -> None: ...

    @abstractmethod
    def journeys_on_line(self, line_id: str) -> list[str]: ...


class ImpactRecorder(ABC):
    # gemmer forstyrrelser, vurderinger og events, så man kan se årsagskæden
    @abstractmethod
    def save_disruption(self, disruption: Disruption) -> None: ...

    @abstractmethod
    def save_evaluation(self, journey_id: str, evaluation: ImpactEvaluation) -> None: ...

    @abstractmethod
    def save_events(self, events: list) -> None: ...
