import json
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

from api.config import get_settings
from application.ports import ActiveJourneyReadModel, ImpactRecorder
from domain.assessor import TransferThreatAssessor
from domain.ports import JourneyWatchRepository, NotificationSender
from infrastructure.log_sender import LogNotificationSender
from infrastructure.metered_predictor import MeteredPredictor
from infrastructure.mysql import MySqlStore, connect
from infrastructure.predictor import JsonLogisticPredictor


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


def lav_assessor(settings) -> TransferThreatAssessor:
    # bruger modellen, hvis den er slået til og filen findes. Ellers kun reglen
    if settings.ml_enabled and Path(settings.ml_model_path).exists():
        data = json.loads(Path(settings.ml_model_path).read_text(encoding="utf-8"))
        return TransferThreatAssessor(MeteredPredictor(JsonLogisticPredictor.from_file(settings.ml_model_path)),
                                      data["grænse"])
    return TransferThreatAssessor()
