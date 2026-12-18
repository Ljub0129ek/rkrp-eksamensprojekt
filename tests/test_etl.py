import pandas as pd
import pytest

from etl.pipeline import AfstemningFejlede, afstem, byg_gold, koer, tjek_vurderinger


def bronze(**rettelser):
    b = {
        "disruption": pd.DataFrame([
            {"disruption_id": "d1", "line_id": "TOG-A", "kind": "delay", "delay_minutes": 10,
             "assessed_at": "2026-12-01 07:30:00"},
            {"disruption_id": "d2", "line_id": "BUS-5A", "kind": "cancellation", "delay_minutes": 0,
             "assessed_at": "2026-12-01 12:00:00"},
        ]),
        "transfer": pd.DataFrame([
            {"transfer_id": "t1", "journey_id": "j1", "buffer_minutes": 6},
            {"transfer_id": "t2", "journey_id": "j2", "buffer_minutes": 4},
        ]),
        "impact_evaluation": pd.DataFrame([
            {"evaluation_id": "e1", "journey_id": "j1", "transfer_id": "t1", "disruption_id": "d1",
             "threatened": 1, "miss_probability": 0.8, "evaluated_at": "2026-12-01 07:30:05"},
            {"evaluation_id": "e2", "journey_id": "j2", "transfer_id": "t2", "disruption_id": "d2",
             "threatened": 1, "miss_probability": None, "evaluated_at": "2026-12-01 12:00:05"},
        ]),
        "impact_notification": pd.DataFrame([
            {"notification_id": "n1", "transfer_id": "t1", "disruption_id": "d1"},
        ]),
    }
    b.update(rettelser)
    return b


def test_gold_har_ingen_rejse_eller_skift_id():
    b = bronze()
    gyldige, _ = tjek_vurderinger(b)
    for tabel in byg_gold(gyldige, b).values():
        assert "journey_id" not in tabel.columns
        assert "transfer_id" not in tabel.columns


def test_notified_og_grain():
    b = bronze()
    fakta = byg_gold(tjek_vurderinger(b)[0], b)["fact_disruption_impact"]
    assert len(fakta) == 2  # én række pr. vurdering
    assert fakta.set_index("evaluation_id")["notified"].to_dict() == {"e1": 1, "e2": 0}


def test_ugyldig_raekke_gaar_i_karantaene():
    b = bronze()
    b["transfer"].loc[0, "buffer_minutes"] = -2
    gyldige, karantaene = tjek_vurderinger(b)
    assert len(gyldige) == 1
    assert karantaene["aarsag"].tolist() == ["ugyldig buffer"]


def test_left_join_taber_ikke_raekker_uden_match():
    b = bronze()
    b["disruption"] = b["disruption"].iloc[1:]  # d1 mangler
    gyldige, karantaene = tjek_vurderinger(b)
    assert len(gyldige) + len(karantaene) == 2  # ingen rækker er forsvundet


def test_koer_to_gange_giver_samme_gold(tmp_path):
    b = bronze()
    koer(b, tmp_path)
    foerste = (tmp_path / "gold" / "fact_disruption_impact.csv").read_text()
    koer(b, tmp_path)
    assert (tmp_path / "gold" / "fact_disruption_impact.csv").read_text() == foerste


def test_afstemning_fejler_ved_afvigelse():
    afstem(10, 7, 3)
    with pytest.raises(AfstemningFejlede):
        afstem(10, 7, 2)
