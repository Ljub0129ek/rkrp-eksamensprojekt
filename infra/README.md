# Azure-design (ikke kørt)

Det her er et **design**. Ingen af filerne er kørt mod en Azure-konto.

- `infra/main.bicep`: Container Apps til API'et, MySQL Flexible Server, Log Analytics.
- `.github/workflows/deploy-azure.yml`: starter kun i hånden. Henter image fra `ghcr.io` og deployer skabelonen.

## Hvad der skal være på plads, før det kan køre
1. En Azure-konto, en resource group og et app-login med OIDC. GitHub-secrets: `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `DB_PASSWORD`, `API_KEYS`. <!-- pragma: allowlist secret -->
2. Et GitHub-miljø `produktion` med godkendelse.
3. Image i `ghcr.io`. Pakken skal være læsbar for Container Apps (public, eller med login i skabelonen). Image-push i CI virker ikke endnu (adgang afvist).
4. Databasen har ingen tabeller. Kør `mysql-init/01_schema.sql` én gang. Der er ingen migreringsværktøj.

## Kendte huller
- API'et bruger ikke TLS mod databasen. Azure MySQL kræver TLS som standard, så forbindelsen vil fejle, før koden får en SSL-indstilling.
- Databasen er åben for Azure-tjenester. Privat netværk er ikke med.
- Hemmeligheder ligger som Container Apps-secrets, ikke i Key Vault.
- Der er kun én kopi af API'et, fordi rate limit ligger i hukommelsen.
- Skabelonen er kun kontrolleret med `bicep build`. Ressourcerne er ikke oprettet.

## Rollback
Kør workflowet igen med et ældre `image_tag`. Databaseændringer rulles ikke tilbage.
