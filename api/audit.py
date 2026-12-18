import logging

import pymysql

from api.config import get_settings

log = logging.getLogger("audit")


class MySqlAudit:
    # skriver én række pr. kald. Der gemmes aldrig nøgle eller body
    def write(self, client_id: str, method: str, path: str, status_code: int) -> None:
        s = get_settings()
        try:
            conn = pymysql.connect(host=s.db_host, port=s.db_port, user=s.db_user,
                                   password=s.db_password, database=s.db_name, autocommit=True)
            try:
                with conn.cursor() as cur:
                    cur.execute("INSERT INTO audit_log (client_id, method, path, status_code) "
                                "VALUES (%s, %s, %s, %s)", (client_id, method, path[:255], status_code))
            finally:
                conn.close()
        except Exception:
            # audit-fejl må ikke vælte selve kaldet
            log.exception("kunne ikke skrive audit-log")


class InMemoryAudit:
    def __init__(self):
        self.raekker = []

    def write(self, client_id, method, path, status_code):
        self.raekker.append((client_id, method, path, status_code))
