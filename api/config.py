import os

# læser indstillinger fra miljøvariabler (.env bliver læst af Docker Compose)


class Settings:
    def __init__(self):
        self.db_host = os.getenv("DB_HOST", "localhost")
        self.db_port = int(os.getenv("DB_PORT", "3306"))
        self.db_name = os.getenv("DB_NAME", "journey_impact")
        self.db_user = os.getenv("DB_USER", "app")
        self.db_password = os.getenv("DB_PASSWORD", "")
        self.rate_limit_per_minute = int(os.getenv("RATE_LIMIT_PER_MINUTE", "60"))
        # model til tidlig advarsel. Sæt ML_ENABLED=false for kun at bruge reglen
        self.ml_enabled = os.getenv("ML_ENABLED", "true").lower() == "true"
        self.ml_model_path = os.getenv("ML_MODEL_PATH", "ml/model.json")
        self.api_keys = self._laes_noegler(os.getenv("API_KEYS", ""))

    @staticmethod
    def _laes_noegler(tekst: str) -> dict:
        # format: klient1:nøgle1,klient2:nøgle2  ->  {klient: nøgle}
        noegler = {}
        for del_ in tekst.split(","):
            if ":" in del_:
                klient, noegle = del_.split(":", 1)
                if klient.strip() and noegle.strip():
                    noegler[klient.strip()] = noegle.strip()
        return noegler


def get_settings() -> Settings:
    return Settings()
