import dataclasses
import json
import uuid

import pymysql

from application.ports import ActiveJourneyReadModel, ImpactRecorder
from domain.journey_watch import ImpactNotification, JourneyWatch, Transfer
from domain.ports import JourneyWatchRepository
from domain.values import Cause, Disruption, ImpactEvaluation, Line


def connect(settings):
    # én forbindelse pr. request. Commit sker i api-laget
    return pymysql.connect(
        host=settings.db_host,
        port=settings.db_port,
        user=settings.db_user,
        password=settings.db_password,
        database=settings.db_name,
        charset="utf8mb4",
        autocommit=False,
        cursorclass=pymysql.cursors.DictCursor,
    )


class MySqlStore(JourneyWatchRepository, ActiveJourneyReadModel, ImpactRecorder):
    # alle tre porte bruger samme forbindelse, så de kan ligge i samme transaktion

    def __init__(self, conn):
        self.conn = conn

    # --- JourneyWatchRepository ---

    def get(self, journey_id):
        with self.conn.cursor() as cur:
            cur.execute("SELECT status FROM journey_watch WHERE journey_id=%s", (journey_id,))
            raekke = cur.fetchone()
            if raekke is None:
                return None
            cur.execute("SELECT * FROM transfer WHERE journey_id=%s ORDER BY sequence_no", (journey_id,))
            transfers = [Transfer(r["transfer_id"], Line(r["from_line_id"]), Line(r["to_line_id"]),
                                  r["buffer_minutes"]) for r in cur.fetchall()]
            cur.execute("SELECT * FROM impact_notification WHERE journey_id=%s", (journey_id,))
            notifications = [ImpactNotification(
                r["notification_id"], r["transfer_id"], r["disruption_id"], Line(r["line_id"]),
                Cause(r["cause_kind"], r["cause_text"]), r["dispatched_at"]) for r in cur.fetchall()]
        return JourneyWatch(journey_id, transfers, notifications, raekke["status"])

    def save(self, watch):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT INTO journey_watch (journey_id, status) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE status=VALUES(status), "
                "completed_at=IF(VALUES(status)='completed', NOW(), completed_at)",
                (watch.journey_id, watch.status))
            for nr, t in enumerate(watch.transfers, start=1):
                cur.execute(
                    "INSERT IGNORE INTO transfer (transfer_id, journey_id, from_line_id, to_line_id, "
                    "buffer_minutes, sequence_no) VALUES (%s, %s, %s, %s, %s, %s)",
                    (t.transfer_id, watch.journey_id, t.from_line.line_id, t.to_line.line_id,
                     t.buffer_minutes, nr))
            for n in watch.notifications:
                # INSERT IGNORE: den unikke nøgle stopper dubletter
                cur.execute(
                    "INSERT IGNORE INTO impact_notification (notification_id, journey_id, transfer_id, "
                    "disruption_id, line_id, cause_kind, cause_text, dispatched_at) "
                    "VALUES (%s, %s, %s, %s, %s, %s, %s, %s)",
                    (n.notification_id, watch.journey_id, n.transfer_id, n.disruption_id,
                     n.line.line_id, n.cause.kind, n.cause.text, n.dispatched_at))

    # --- ActiveJourneyReadModel ---

    def add(self, journey_id, line_ids):
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM active_journey_line WHERE journey_id=%s", (journey_id,))
            for line_id in line_ids:
                cur.execute("INSERT INTO active_journey_line (journey_id, line_id) VALUES (%s, %s)",
                            (journey_id, line_id))

    def remove(self, journey_id):
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM active_journey_line WHERE journey_id=%s", (journey_id,))

    def journeys_on_line(self, line_id):
        with self.conn.cursor() as cur:
            cur.execute("SELECT journey_id FROM active_journey_line WHERE line_id=%s "
                        "ORDER BY journey_id", (line_id,))
            return [r["journey_id"] for r in cur.fetchall()]

    # --- ImpactRecorder ---

    def save_disruption(self, disruption: Disruption):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT IGNORE INTO disruption (disruption_id, line_id, kind, delay_minutes) "
                "VALUES (%s, %s, %s, %s)",
                (disruption.disruption_id, disruption.line.line_id, disruption.kind,
                 disruption.delay_minutes))

    def save_evaluation(self, journey_id, evaluation: ImpactEvaluation):
        with self.conn.cursor() as cur:
            cur.execute(
                "INSERT IGNORE INTO impact_evaluation (evaluation_id, journey_id, transfer_id, "
                "disruption_id, threatened, miss_probability) VALUES (%s, %s, %s, %s, %s, %s)",
                (str(uuid.uuid4()), journey_id, evaluation.transfer_id, evaluation.disruption_id,
                 evaluation.threatened, evaluation.miss_probability))

    def save_events(self, events):
        with self.conn.cursor() as cur:
            for event in events:
                cur.execute(
                    "INSERT INTO domain_event (event_type, journey_id, payload) VALUES (%s, %s, %s)",
                    (type(event).__name__, event.journey_id,
                     json.dumps(dataclasses.asdict(event), default=str)))
