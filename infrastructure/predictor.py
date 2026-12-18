import json
import math
from pathlib import Path

from domain.ports import ThreatPredictor


class JsonLogisticPredictor(ThreatPredictor):
    """Logistisk regression. Koefficienterne står i en JSON-fil.

    Modellen trænes offline (ml/traen.py). Her regner vi kun sigmoid.
    Så skal API'et ikke bruge scikit-learn.
    """

    def __init__(self, features: list[str], coef: list[float], intercept: float):
        self.features = features
        self.coef = coef
        self.intercept = intercept

    @classmethod
    def from_file(cls, path) -> "JsonLogisticPredictor":
        data = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls(data["features"], data["coef"], data["intercept"])

    def miss_probability(self, transfer, disruption) -> float | None:
        vaerdier = {
            "buffer_minutes": transfer.buffer_minutes,
            "delay_minutes": disruption.delay_minutes,
        }
        z = self.intercept + sum(c * vaerdier[f] for f, c in zip(self.features, self.coef))
        return 1 / (1 + math.exp(-z))
