# InMemory-adaptere. Bruges i tests, så domænet kan prøves uden database.

from application.ports import ActiveJourneyReadModel, ImpactRecorder
from domain.ports import JourneyWatchRepository, NotificationSender


class InMemoryJourneyWatchRepository(JourneyWatchRepository):
    def __init__(self):
        self.watches = {}

    def get(self, journey_id):
        return self.watches.get(journey_id)

    def save(self, watch):
        self.watches[watch.journey_id] = watch


class InMemoryActiveJourneyReadModel(ActiveJourneyReadModel):
    def __init__(self):
        self.lines = {}  # journey_id -> linjer

    def add(self, journey_id, line_ids):
        self.lines[journey_id] = list(line_ids)

    def remove(self, journey_id):
        self.lines.pop(journey_id, None)

    def journeys_on_line(self, line_id):
        return [j for j, linjer in self.lines.items() if line_id in linjer]


class InMemoryImpactRecorder(ImpactRecorder):
    def __init__(self):
        self.disruptions = []
        self.evaluations = []
        self.events = []

    def save_disruption(self, disruption):
        self.disruptions.append(disruption)

    def save_evaluation(self, journey_id, evaluation):
        self.evaluations.append((journey_id, evaluation))

    def save_events(self, events):
        self.events.extend(events)


class RecordingNotificationSender(NotificationSender):
    # sender ikke noget, men husker hvad der blev sendt
    def __init__(self):
        self.sent = []

    def send(self, notification):
        self.sent.append(notification)
