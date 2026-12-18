import json
from pathlib import Path

import pytest

from domain.assessor import TransferThreatAssessor
from domain.journey_watch import Transfer
from domain.ports import ThreatPredictor
from domain.values import Disruption, Line, ThreatThreshold
from infrastructure.predictor import JsonLogisticPredictor

tog = Line("tog")
bus = Line("bus")
skift = Transfer("t1", tog, bus, buffer_minutes=8)
graense = ThreatThreshold()


class FastSandsynlighed(ThreatPredictor):
    def __init__(self, p):
        self.p = p

    def miss_probability(self, transfer, disruption):
        return self.p


class Fejler(ThreatPredictor):
    def miss_probability(self, transfer, disruption):
        raise RuntimeError("modellen er nede")


def test_regel_alene_giver_ingen_sandsynlighed():
    e = TransferThreatAssessor().assess(skift, Disruption("d1", tog, "delay", 2), graense)
    assert not e.threatened
    assert e.miss_probability is None


def test_model_kan_give_tidlig_advarsel():
    # regel: 8 - 4 = 4 min tilbage, ikke truet. Modellen siger 0,7
    a = TransferThreatAssessor(FastSandsynlighed(0.7), min_probability=0.5)
    e = a.assess(skift, Disruption("d1", tog, "delay", 4), graense)
    assert e.threatened
    assert e.miss_probability == 0.7


def test_model_kan_ikke_fjerne_regelens_varsel():
    # regel: 8 - 10 er under 3, truet. Modellen siger 0,01
    a = TransferThreatAssessor(FastSandsynlighed(0.01), min_probability=0.5)
    assert a.assess(skift, Disruption("d1", tog, "delay", 10), graense).threatened


def test_fallback_naar_modellen_fejler():
    a = TransferThreatAssessor(Fejler())
    ok = a.assess(skift, Disruption("d1", tog, "delay", 2), graense)
    assert not ok.threatened and ok.miss_probability is None
    truet = a.assess(skift, Disruption("d2", tog, "delay", 10), graense)
    assert truet.threatened


def test_modellen_bruges_ikke_til_aflysning_eller_forkert_linje():
    a = TransferThreatAssessor(FastSandsynlighed(0.9))
    assert a.assess(skift, Disruption("d1", bus, "delay", 5), graense).miss_probability is None
    assert a.assess(skift, Disruption("d2", tog, "cancellation"), graense).miss_probability is None


def test_json_model_giver_sandsynlighed_mellem_0_og_1():
    model = JsonLogisticPredictor.from_file(Path("ml/model.json"))
    lille = model.miss_probability(skift, Disruption("d1", tog, "delay", 1))
    stor = model.miss_probability(skift, Disruption("d2", tog, "delay", 12))
    assert 0 <= lille < stor <= 1


def test_model_filen_har_de_forventede_felter():
    data = json.loads(Path("ml/model.json").read_text(encoding="utf-8"))
    assert data["features"] == ["buffer_minutes", "delay_minutes"]
    assert len(data["coef"]) == 2
    assert 0 < data["grænse"] < 1


def test_ml_kan_slaas_fra(monkeypatch):
    from api.config import get_settings
    from api.deps import lav_assessor

    monkeypatch.setenv("ML_ENABLED", "false")
    assert lav_assessor(get_settings()).predictor is None
    monkeypatch.setenv("ML_ENABLED", "true")
    assert lav_assessor(get_settings()).predictor is not None


def test_maaling_taeller_kald_og_fejl():
    from infrastructure.metered_predictor import (
        MODEL_FEJL,
        MODEL_KALD,
        MeteredPredictor,
    )

    foer_kald, foer_fejl = MODEL_KALD._value.get(), MODEL_FEJL._value.get()
    assert MeteredPredictor(FastSandsynlighed(0.2)).miss_probability(skift, Disruption("d", tog, "delay", 1)) == 0.2
    with pytest.raises(RuntimeError):
        MeteredPredictor(Fejler()).miss_probability(skift, Disruption("d", tog, "delay", 1))
    assert MODEL_KALD._value.get() == foer_kald + 2
    assert MODEL_FEJL._value.get() == foer_fejl + 1
