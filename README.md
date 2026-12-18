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

Der kører en GitHub Actions-workflow (`.github/workflows/ci.yml`) ved push til main og ved pull requests. Den kører lint (ruff), tests (pytest) og bygger Docker-image. Deploy og secret scanning kommer senere (afsnit 5).

## Brug af AI i koden
Dette afsnit dokumenterer brugen af generativ AI som **værktøj** i udviklingsprocessen (adskilt fra projektets egen ML-model i selve løsningen):
- **Min rolle:** Designvalg, arkitektur, domænemodellering, acceptkriterier samt gennemgang og test af al kode.
- **AI's rolle:** *[Udfyldes løbende med konkret sparring, code review eller eventuel kodegenerering/agentic coding.]*
