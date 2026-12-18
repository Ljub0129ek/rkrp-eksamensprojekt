"""Simulerer syntetiske skift og om de blev misset.

Alle data er opdigtede. Der er ingen rigtige pendlere.
Vigtigt: labelen kommer ikke fra reglen (buffer minus forsinkelse under 3 min).
Den kommer fra skjulte ting, som reglen ikke kender:
  - forsinkelsen vokser ofte videre, mens toget kører
  - tiden man skal bruge til at skifte (gangtid) varierer
  - den næste linje er nogle gange selv lidt forsinket
Så reglen er god, men ikke perfekt. Tallene er antagelser.
"""
import numpy as np
import pandas as pd


def simuler(antal: int = 6000, dage: int = 60, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    buffer = rng.integers(2, 16, antal)                       # minutter mellem linjerne
    forsinkelse = np.clip(np.round(rng.exponential(5, antal)), 1, 30).astype(int)

    vokser = rng.normal(0.25 * forsinkelse, 1.5)              # forsinkelsen vokser videre
    slut_forsinkelse = np.maximum(0, forsinkelse + vokser)
    gangtid = np.clip(rng.normal(2.5, 1.0, antal), 0.5, 6)    # tid til selve skiftet
    naeste_forsinket = rng.exponential(1.0, antal)            # næste linje kører lidt senere

    misset = (buffer + naeste_forsinket - slut_forsinkelse) < gangtid

    df = pd.DataFrame({
        "dag": np.sort(rng.integers(0, dage, antal)),         # sorteret, så vi kan dele efter tid
        "buffer_minutes": buffer,
        "delay_minutes": forsinkelse,
        "misset": misset.astype(int),
    })
    return df


if __name__ == "__main__":
    data = simuler()
    data.to_csv("ml/data/syntetiske_skift.csv", index=False)
    print(len(data), "rækker. Andel misset:", round(data["misset"].mean(), 3))
