# RKRP Eksamensprojekt

Eksamensprojekt i *6.2 Design, Konstruktion og Implementering* (6. semester) med udgangspunkt i **Rejsekort & Rejseplan A/S (RKRP)**.  
Arkitektur, domænemodel, teknisk opsætning og datagrundlag udfyldes løbende i takt med analysen i rapportens Afsnit 1–7.

## Projektbeskrivelse & kobling til rapport
*[Udfyldes efter Fase 1–3, når problemfelt, kritiske kapabiliteter og Bounded Context er låst.]*

## Arkitektur & mappestruktur
```
domain/          ren Python, ingen FastAPI eller MySQL
application/     use cases og policy
infrastructure/  MySQL, InMemory og ACL
api/             FastAPI (endpoints, validering, nøgle)
tests/           tests
mysql-init/      tabeller og testdata
```
Skelettet er lagt. Domænekoden kommer efter designet i afsnit 4.

## Lokal opstart & miljøvariabler
1. Kopier `.env.example` til `.env` og udfyld adgangskoderne.
2. Kør `docker compose up --build`.
3. Tjek `http://localhost:8000/health` og `http://localhost:8000/metrics`.

Tests lokalt: `pip install -r requirements.txt` og så `pytest`.
Tests mod databasen kører kun med `DB_INTEGRATION=1` og en kørende MySQL. CI starter en MySQL-container til dem.

## Overvågning (Prometheus og Grafana)

`docker compose up --build` starter også Prometheus og Grafana.

- Prometheus: `http://localhost:9090`. Den henter `/metrics` fra API'et hvert 5. sekund. `/metrics` er åben, så der skal ingen API-nøgle til.
- Grafana: `http://localhost:3000`. Log ind med `admin` / `admin` (kun til lokal brug). Dashboardet "API og ML" ligger allerede i Grafana.
- Dashboardet viser svartid, antal kald, fejlrate pr. rute og ML-inferenstid. Det er gemt som JSON i `monitoring/grafana/dashboards/api.json`.
- Kør `python scripts/demo.py <nøgle>` for at skabe trafik.

## API og demo
Alle endpoints kræver headeren `X-API-Key` (også GET). `/health` og `/metrics` er åbne.

| Metode og sti | Hvad | Svar |
|---|---|---|
| `POST /journeys` | registrer rejse (JourneyRegistered) | 201 |
| `GET /journeys/{id}` | se rejse | 200 / 404 |
| `POST /journeys/{id}/complete` | afslut rejse | 200 / 404 |
| `GET /journeys/{id}/notifications` | se varsler | 200 / 404 |
| `POST /disruptions` | modtag vurderet forstyrrelse | 202 |

Demo (efter `docker compose up --build`, med en nøgle fra `API_KEYS` i `.env`):
`python scripts/demo.py <nøgle>`. Swagger ligger på `http://localhost:8000/docs`.

Testdata er syntetiske (seks pendlerrejser i `mysql-init/02_seed.sql`).

## Sikkerhed, test & CI/CD
- API-nøgle på alle ruter. Nøglerne ligger i miljøvariabler og aldrig i koden. Uden nøgler afvises alt.
- Pydantic afviser ukendte felter, så lokation og andre persondata ikke kan komme ind.
- Rate limiting pr. klient giver 429. Den ligger i hukommelsen og virker kun med én proces.
- Audit-log i databasen: klient, metode, sti og statuskode. Aldrig nøglen eller body.
- Fejl giver et almindeligt svar uden detaljer. Detaljerne står kun i loggen.

Der kører en GitHub Actions-workflow (`.github/workflows/ci.yml`) ved push til main og ved pull requests.

- Lint (ruff) og tests (pytest).
- `bandit` søger efter usikker kode. `detect-secrets` søger efter hemmeligheder i filerne.
- Docker-build og integrationstests mod en rigtig MySQL 8.4.
- Ved push til main bygges image og skubbes til `ghcr.io` med tag på commit og `latest`. Det step har kørt én gang på main og fik "denied" fra registret til sidst. Adgangen til pakken skal rettes, før det virker.
- Deploy til en cloud er ikke sat op. Det er beskrevet som design i rapporten.

**Overvågning.** `/metrics` viser tal til Prometheus: `http_requests_total` og `http_request_seconds` pr. rute, `notifications_sent_total`, `disruptions_filtered_total` og for modellen `ml_predictions_total`, `ml_errors_total` og `ml_inference_seconds`. Grafana er ikke sat op.

**Rollback.** Hvert image har et tag med commit. Man ruller tilbage ved at starte forrige tag igen. Databaseændringer rulles ikke tilbage automatisk.

## ML: tidlig advarsel (ThreatPredictor)

Reglen A7 (buffer minus forsinkelse under 3 min) er stadig kernen. Ovenpå ligger en lille model, som kan give en tidlig advarsel.

- Porten `ThreatPredictor` ligger i `domain/ports.py`. `TransferThreatAssessor` bruger den.
- Reglen gælder altid først. Modellen kan kun lægge en advarsel til. Fejler den, bruges kun reglen.
- Modellen er en logistisk regression. Koefficienterne står i `ml/model.json`. Adapteren `infrastructure/predictor.py` regner sigmoid. API'et bruger ikke scikit-learn.
- Modellen bruges kun til forsinkelser på linjen, man kommer fra.
- Slå den fra med `ML_ENABLED=false`.
- Sandsynligheden gemmes i `impact_evaluation.miss_probability`. Har du en gammel database, så kør `docker compose down -v` først, så schemaet bliver oprettet igen.

Træning og evaluering sker offline. Kør `pip install -r requirements-ml.txt`, derefter `python ml/simuler.py` og `python ml/traen.py`. Resultatet står i `ml/evaluering.md`.

**Begrænsninger:** Alle data er syntetiske. Labelen kommer fra en simulering med skjulte variable, ikke fra rigtige pendlere. Resultatet viser, at metoden virker. Det viser ikke, hvordan modellen klarer sig i virkeligheden. Omkostningerne (1 og 10) er antagelser.

## Dataflow og ETL (til analyse)

`etl/pipeline.py` henter data fra MySQL (drift) og laver et stjerneskema (analyse).

- **Bronze:** rå udtræk af `disruption`, `transfer`, `impact_evaluation` og `impact_notification`.
- **Silver:** kvalitetstjek. Ugyldige rækker (fx negativ buffer, ukendt type, sandsynlighed uden for 0-1) går i `data/karantaene/`.
- **Gold:** `fact_disruption_impact` og dimensionerne `dim_line`, `dim_disruption_kind` og `dim_date_time`. Én faktarække pr. vurdering.
- `journey_id` og `transfer_id` kommer ikke med i gold. Så kan ingen koble en hændelse til én pendlers rejsemønster.
- Fire værn mod stille fejl: karantæne, kørsel to gange giver samme resultat, LEFT JOIN og afstemning (bronze = gold + karantæne, ellers stopper scriptet).
- `ekstra/linjer_punktlighed.csv` er en syntetisk ekstra datakilde (passagerer og punktlighed pr. linje) til Power BI.

Kør: `pip install -r requirements-ml.txt`, `python -m scripts.fyld_demo_data` (opdigtede data) og `python -m etl.pipeline`. Resultatet ligger i `data/` og er ikke i Git.

## Brug af AI i koden
Dette afsnit dokumenterer brugen af generativ AI som **værktøj** i udviklingsprocessen (adskilt fra projektets egen ML-model i selve løsningen):
- **Min rolle:** Designvalg, arkitektur, domænemodellering, acceptkriterier samt gennemgang og test af al kode.
- **AI's rolle:** Claude (Anthropic, model Claude Sonnet 5.5) har skrevet koden i repoet ud fra mit design. Det gælder `domain/`, `application/`, `infrastructure/`, `api/`, testene, `mysql-init/`, Docker-opsætningen, CI-workflowen og `scripts/demo.py`. Det kaldes agentic coding. Claude har også tegnet diagrammerne til afsnit 4 som Mermaid og kritiseret mine udkast til rapporten.
- **Hvad jeg har bestemt:** Domænemodellen fra afsnit 3, valget af regelbaseret domain service, API-reglerne (nøgle på alle ruter, 201 og 202) og at figurerne skal rettes efter koden. Jeg har godkendt designet, før koden blev skrevet.
- **Sådan kan man se det i repoet:** Hver ændring er et issue, en branch og en pull request. Commits fra Claude har `Co-Authored-By: Claude` i beskeden. PR'erne har assignee og review hos mig.
- **Kontrol:** Reglerne er enhedstestet. Databasen testes mod en rigtig MySQL i CI. Jeg har kørt systemet og demoen selv. Jeg gennemgår koden, så jeg kan forklare den til den mundtlige prøve.
- **Kendte begrænsninger:** Rate limiten ligger i hukommelsen. Udsendelsen af varsler sker før commit og er kun simuleret via loggen. Tærsklen på tre minutter er en antagelse.
