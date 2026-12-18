from collections.abc import Callable
from dataclasses import dataclass

from api.config import get_settings
from application.ports import ActiveJourneyReadModel, ImpactRecorder
from domain.ports import JourneyWatchRepository, NotificationSender
from infrastructure.log_sender import LogNotificationSender
from infrastructure.mysql import MySqlStore, connect


@dataclass
class Services:
    repo: JourneyWatchRepository
    read_model: ActiveJourneyReadModel
    recorder: ImpactRecorder
    sender: NotificationSender
    commit: Callable
    rollback: Callable


def get_services():
    # én databaseforbindelse pr. kald. Endpointet kalder commit selv
    conn = connect(get_settings())
    store = MySqlStore(conn)
    try:
        yield Services(store, store, store, LogNotificationSender(), conn.commit, conn.rollback)
    finally:
        conn.rollback()
        conn.close()
