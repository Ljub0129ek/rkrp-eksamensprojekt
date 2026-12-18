import os

# læser indstillinger fra miljøvariabler (.env bliver læst af Docker Compose)


class Settings:
    def __init__(self):
        self.db_host = os.getenv("DB_HOST", "localhost")
        self.db_port = int(os.getenv("DB_PORT", "3306"))
        self.db_name = os.getenv("DB_NAME", "journey_impact")
        self.db_user = os.getenv("DB_USER", "app")
        self.db_password = os.getenv("DB_PASSWORD", "")


def get_settings() -> Settings:
    return Settings()
