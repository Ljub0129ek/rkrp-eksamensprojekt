"""ETL fra MySQL (drift) til et stjerneskema (analyse). Bronze, silver og gold.

Kør fra projektets rod:  python -m etl.pipeline
Gold skrives som CSV i data/gold/. Journey-id og transfer-id kommer ikke med i gold.
Så kan ingen koble en hændelse til én pendlers rejsemønster.
"""
from pathlib import Path

import pandas as pd

GYLDIGE_KIND = {"delay", "cancellation"}
# faste forespørgsler. Ingen input kommer ind i SQL
FORESPOERGSLER = {
    "disruption": "SELECT * FROM disruption",
    "transfer": "SELECT * FROM transfer",
    "impact_evaluation": "SELECT * FROM impact_evaluation",
    "impact_notification": "SELECT * FROM impact_notification",
}


class AfstemningFejlede(Exception):
    pass


# ---------- bronze: rå udtræk, uændret ----------

def hent_bronze(conn) -> dict[str, pd.DataFrame]:
    bronze = {}
    with conn.cursor() as cur:
        for tabel, sql in FORESPOERGSLER.items():
            cur.execute(sql)
            kolonner = [k[0] for k in cur.description]
            bronze[tabel] = pd.DataFrame(cur.fetchall(), columns=kolonner)
    return bronze


# ---------- silver: rens og kvalitetstjek ----------

def tjek_vurderinger(bronze: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Returnerer (gyldige, karantæne). Karantæne har en kolonne med årsagen."""
    ev = bronze["impact_evaluation"].copy()
    di = bronze["disruption"].add_prefix("d_")
    tr = bronze["transfer"][["transfer_id", "buffer_minutes"]]

    # LEFT JOIN, så vurderinger uden match ikke forsvinder stille
    df = (ev.merge(di, left_on="disruption_id", right_on="d_disruption_id", how="left")
            .merge(tr, on="transfer_id", how="left"))

    df["evaluated_at"] = pd.to_datetime(df["evaluated_at"], errors="coerce")
    fejl = pd.Series("", index=df.index)

    def marker(maske, tekst):
        nonlocal fejl
        fejl = fejl.where(~maske | (fejl != ""), tekst)

    marker(df["d_line_id"].isna() | (df["d_line_id"].astype(str).str.strip() == ""), "mangler linje")
    marker(~df["d_kind"].isin(GYLDIGE_KIND), "ugyldig type")
    marker(df["d_delay_minutes"].isna() | (df["d_delay_minutes"] < 0), "ugyldig forsinkelse")
    marker(df["buffer_minutes"].isna() | (df["buffer_minutes"] < 0), "ugyldig buffer")
    marker(df["evaluated_at"].isna(), "ugyldig dato")
    p = df["miss_probability"]
    marker(p.notna() & ((p < 0) | (p > 1)), "sandsynlighed uden for 0-1")

    return df[fejl == ""].copy(), df[fejl != ""].assign(aarsag=fejl[fejl != ""])


# ---------- gold: stjerneskema ----------

def byg_gold(gyldige: pd.DataFrame, bronze: dict) -> dict[str, pd.DataFrame]:
    varslede = set(bronze["impact_notification"]["transfer_id"] + "|" +
                   bronze["impact_notification"]["disruption_id"])
    g = gyldige.drop_duplicates(subset="evaluation_id").copy()  # idempotens
    g["notified"] = (g["transfer_id"] + "|" + g["disruption_id"]).isin(varslede).astype(int)
    g["date_key"] = g["evaluated_at"].dt.strftime("%Y%m%d%H").astype(int)

    fakta = pd.DataFrame({
        "evaluation_id": g["evaluation_id"],
        "line_id": g["d_line_id"],
        "kind": g["d_kind"],
        "date_key": g["date_key"],
        "threatened": g["threatened"].astype(int),
        "notified": g["notified"],
        "delay_minutes": g["d_delay_minutes"],
        "buffer_minutes": g["buffer_minutes"],
        "ml_probability": g["miss_probability"],
    }).sort_values("evaluation_id").reset_index(drop=True)

    dim_line = pd.DataFrame({"line_id": sorted(fakta["line_id"].unique())})
    dim_kind = pd.DataFrame({"kind": sorted(fakta["kind"].unique())})
    tid = g["evaluated_at"].dt.floor("h").drop_duplicates().sort_values()
    dim_tid = pd.DataFrame({
        "date_key": tid.dt.strftime("%Y%m%d%H").astype(int),
        "date": tid.dt.date,
        "hour": tid.dt.hour,
        "weekday": tid.dt.day_of_week,
        "rush_hour": tid.dt.hour.isin([7, 8, 16, 17]).astype(int),
    }).reset_index(drop=True)
    return {"fact_disruption_impact": fakta, "dim_line": dim_line,
            "dim_disruption_kind": dim_kind, "dim_date_time": dim_tid}


def afstem(bronze_antal: int, gold_antal: int, karantaene_antal: int, dubletter: int = 0) -> None:
    # alle bronze-rækker skal være enten i gold, i karantæne eller en dublet
    if bronze_antal != gold_antal + karantaene_antal + dubletter:
        raise AfstemningFejlede(
            f"bronze {bronze_antal} er ikke gold {gold_antal} + karantæne {karantaene_antal}"
            f" + dubletter {dubletter}")


def koer(bronze: dict, ud: Path = Path("data")) -> dict:
    gyldige, karantaene = tjek_vurderinger(bronze)
    gold = byg_gold(gyldige, bronze)
    dubletter = len(gyldige) - len(gold["fact_disruption_impact"])
    afstem(len(bronze["impact_evaluation"]), len(gold["fact_disruption_impact"]),
           len(karantaene), dubletter)

    for mappe, tabeller in (("bronze", bronze), ("gold", gold)):
        (ud / mappe).mkdir(parents=True, exist_ok=True)
        for navn, df in tabeller.items():
            df.to_csv(ud / mappe / f"{navn}.csv", index=False)
    (ud / "karantaene").mkdir(parents=True, exist_ok=True)
    karantaene.to_csv(ud / "karantaene" / "impact_evaluation.csv", index=False)
    return {"bronze": len(bronze["impact_evaluation"]),
            "gold": len(gold["fact_disruption_impact"]), "karantaene": len(karantaene)}


if __name__ == "__main__":
    from api.config import get_settings
    from infrastructure.mysql import connect

    forbindelse = connect(get_settings())
    try:
        print(koer(hent_bronze(forbindelse)))
    finally:
        forbindelse.close()
