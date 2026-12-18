"""Træner modellen offline og skriver ml/model.json og ml/evaluering.md.

Kør fra projektets rod:  python ml/simuler.py && python ml/traen.py
Kræver scikit-learn (requirements-ml.txt). API'et skal ikke bruge det.
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

FEATURES = ["buffer_minutes", "delay_minutes"]
MIN_BUFFER = 3          # reglen A7
KOST_FP = 1             # unødigt varsel (alarmtræthed). Antagelse
KOST_FN = 10            # misset skift uden varsel. Antagelse


def regel(df) -> np.ndarray:
    return ((df["buffer_minutes"] - df["delay_minutes"]) < MIN_BUFFER).to_numpy().astype(int)


def maal(y, pred) -> dict:
    tp = int(((y == 1) & (pred == 1)).sum())
    fp = int(((y == 0) & (pred == 1)).sum())
    fn = int(((y == 1) & (pred == 0)).sum())
    tn = int(((y == 0) & (pred == 0)).sum())
    return {
        "tp": tp, "fp": fp, "fn": fn, "tn": tn,
        "precision": round(tp / (tp + fp), 3) if tp + fp else 0.0,
        "recall": round(tp / (tp + fn), 3) if tp + fn else 0.0,
        "kost": fp * KOST_FP + fn * KOST_FN,
    }


def vaelg_graense(y, r, p) -> float:
    # vælger den grænse, der giver lavest kost på træningsdata
    bedste, bedste_kost = 0.5, None
    for g in np.arange(0.05, 0.96, 0.05):
        kost = maal(y, np.maximum(r, (p >= g).astype(int)))["kost"]
        if bedste_kost is None or kost < bedste_kost:
            bedste, bedste_kost = round(float(g), 2), kost
    return bedste


def main():
    df = pd.read_csv("ml/data/syntetiske_skift.csv")
    # del efter tid: de første 80 % af dagene til træning, resten til test
    graense_dag = int(df["dag"].quantile(0.8))
    train, test = df[df["dag"] <= graense_dag], df[df["dag"] > graense_dag]

    model = LogisticRegression(max_iter=1000).fit(train[FEATURES], train["misset"])
    p_train = model.predict_proba(train[FEATURES])[:, 1]
    p_test = model.predict_proba(test[FEATURES])[:, 1]
    graense = vaelg_graense(train["misset"].to_numpy(), regel(train), p_train)

    y = test["misset"].to_numpy()
    r = regel(test)
    raekker = {
        "Regel alene (A7)": maal(y, r),
        "Model alene (grænse 0,5)": maal(y, (p_test >= 0.5).astype(int)),
        f"Regel + model (grænse {graense})": maal(y, np.maximum(r, (p_test >= graense).astype(int))),
    }

    # simpelt tjek pr. størrelse af forsinkelse
    kombineret = np.maximum(r, (p_test >= graense).astype(int))
    segmenter = {}
    for navn, maske in [("forsinkelse 1-4 min", test["delay_minutes"] <= 4),
                        ("forsinkelse 5-9 min", test["delay_minutes"].between(5, 9)),
                        ("forsinkelse 10+ min", test["delay_minutes"] >= 10)]:
        m = maske.to_numpy()
        segmenter[navn] = {"regel": maal(y[m], r[m]), "kombineret": maal(y[m], kombineret[m])}

    Path("ml/model.json").write_text(json.dumps({
        "features": FEATURES,
        "coef": [round(float(c), 4) for c in model.coef_[0]],
        "intercept": round(float(model.intercept_[0]), 4),
        "grænse": graense,
        "trænet_på": "syntetiske data, seed 42",
    }, indent=2, ensure_ascii=False), encoding="utf-8")

    linjer = [
        "# Evaluering af ThreatPredictor",
        "",
        "Alle data er syntetiske. Labelen kommer fra en simulering (`ml/simuler.py`), ikke fra rigtige pendlere.",
        "Resultatet viser, at metoden virker. Det viser ikke, hvordan en rigtig model ville klare sig.",
        f"Omkostninger er antagelser: unødigt varsel = {KOST_FP}, misset skift = {KOST_FN}.",
        f"Træning: dag 0 til {graense_dag} ({len(train)} rækker). Test: resten ({len(test)} rækker).",
        f"Andel misset i test: {round(float(y.mean()), 3)}.",
        "",
        "| Strategi | TP | FP | FN | Precision | Recall | Kost |",
        "|---|---|---|---|---|---|---|",
    ]
    for navn, m in raekker.items():
        linjer.append(f"| {navn} | {m['tp']} | {m['fp']} | {m['fn']} | {m['precision']} | {m['recall']} | {m['kost']} |")
    linjer += ["", "Pr. størrelse af forsinkelse (regel mod regel + model):", "",
               "| Gruppe | Recall regel | Recall regel + model | Precision regel | Precision regel + model |",
               "|---|---|---|---|---|"]
    for navn, v in segmenter.items():
        linjer.append(f"| {navn} | {v['regel']['recall']} | {v['kombineret']['recall']} | "
                      f"{v['regel']['precision']} | {v['kombineret']['precision']} |")
    Path("ml/evaluering.md").write_text("\n".join(linjer) + "\n", encoding="utf-8")
    print("\n".join(linjer))


if __name__ == "__main__":
    main()
