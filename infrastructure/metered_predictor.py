import time

from prometheus_client import Counter, Histogram

from domain.ports import ThreatPredictor

INFERENS_TID = Histogram("ml_inference_seconds", "Tid pr. kald til modellen")
MODEL_FEJL = Counter("ml_errors_total", "Fejl i modellen (reglen bruges i stedet)")
MODEL_KALD = Counter("ml_predictions_total", "Kald til modellen")


class MeteredPredictor(ThreatPredictor):
    """Pakker en model ind og måler tid og fejl. Domænet ved ikke noget om det."""

    def __init__(self, inner: ThreatPredictor):
        self.inner = inner

    def miss_probability(self, transfer, disruption):
        MODEL_KALD.inc()
        start = time.perf_counter()
        try:
            return self.inner.miss_probability(transfer, disruption)
        except Exception:
            MODEL_FEJL.inc()
            raise  # assessoren bruger så kun reglen
        finally:
            INFERENS_TID.observe(time.perf_counter() - start)
