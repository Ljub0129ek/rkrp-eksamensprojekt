# Evaluering af ThreatPredictor

Alle data er syntetiske. Labelen kommer fra en simulering (`ml/simuler.py`), ikke fra rigtige pendlere.
Resultatet viser, at metoden virker. Det viser ikke, hvordan en rigtig model ville klare sig.
Omkostninger er antagelser: unødigt varsel = 1, misset skift = 10.
Træning: dag 0 til 48 (4886 rækker). Test: resten (1114 rækker).
Andel misset i test: 0.41.

| Strategi | TP | FP | FN | Precision | Recall | Kost |
|---|---|---|---|---|---|---|
| Regel alene (A7) | 390 | 49 | 67 | 0.888 | 0.853 | 719 |
| Model alene (grænse 0,5) | 397 | 44 | 60 | 0.9 | 0.869 | 644 |
| Regel + model (grænse 0.1) | 451 | 181 | 6 | 0.714 | 0.987 | 241 |

Pr. størrelse af forsinkelse (regel mod regel + model):

| Gruppe | Recall regel | Recall regel + model | Precision regel | Precision regel + model |
|---|---|---|---|---|
| forsinkelse 1-4 min | 0.788 | 0.971 | 0.735 | 0.528 |
| forsinkelse 5-9 min | 0.816 | 0.987 | 0.935 | 0.732 |
| forsinkelse 10+ min | 0.944 | 1.0 | 0.994 | 0.97 |
