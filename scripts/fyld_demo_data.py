"""Fylder databasen med syntetiske rejser og forstyrrelser, så ETL og dashboard har noget at vise.

Alle data er opdigtede. Kør fra projektets rod:  python -m scripts.fyld_demo_data
Tidspunkterne bliver spredt over de sidste 14 dage bagefter.
"""
import random
import uuid

from api.config import get_settings
from api.deps import lav_assessor
from application.use_cases import HandleDisruption, RegisterJourney
from domain.journey_watch import JourneyWatch, Transfer
from domain.values import Disruption, Line, ThreatThreshold
from infrastructure.log_sender import LogNotificationSender
from infrastructure.mysql import MySqlStore, connect

LINJER = ["TOG-A", "TOG-B", "S-TOG-F", "METRO-M1", "METRO-M2", "BUS-5A", "BUS-150S", "BUS-250S"]


# random bruges kun til opdigtede demodata, ikke til sikkerhed
def main(antal_rejser=300, antal_forstyrrelser=80, seed=7):
    rng = random.Random(seed)  # nosec B311
    kor = uuid.uuid4().hex[:6]  # så scriptet kan køres flere gange
    conn = connect(get_settings())
    store = MySqlStore(conn)
    try:
        for i in range(antal_rejser):
            fra, til = rng.sample(LINJER, 2)
            skift = Transfer(f"demo-{kor}-{i}-t1", Line(fra), Line(til), rng.randint(2, 15))
            RegisterJourney(store, store).execute(JourneyWatch(f"demo-{kor}-{i}", [skift]))
        conn.commit()

        handler = HandleDisruption(store, store, store, LogNotificationSender(),
                                   lav_assessor(get_settings()), ThreatThreshold())
        ider = []
        for i in range(antal_forstyrrelser):
            linje = Line(rng.choice(LINJER))
            if rng.random() < 0.15:
                d = Disruption(f"demo-{kor}-d{i}", linje, "cancellation")
            else:
                d = Disruption(f"demo-{kor}-d{i}", linje, "delay", int(min(30, rng.expovariate(1 / 5)) + 1))
            handler.execute(d)
            ider.append(d.disruption_id)
        conn.commit()

        # spred tidspunkterne, så der er noget at se pr. dag og time
        with conn.cursor() as cur:
            for did in ider:
                timer = rng.randint(0, 14 * 24)
                cur.execute("UPDATE disruption SET assessed_at = NOW() - INTERVAL %s HOUR "
                            "WHERE disruption_id = %s", (timer, did))
                cur.execute("UPDATE impact_evaluation SET evaluated_at = NOW() - INTERVAL %s HOUR "
                            "WHERE disruption_id = %s", (timer, did))
        conn.commit()
        print("Færdig:", antal_rejser, "rejser og", antal_forstyrrelser, "forstyrrelser")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
