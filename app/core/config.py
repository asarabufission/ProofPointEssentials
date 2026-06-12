from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore",
    )

    APP_NAME: str = "ProofPoint Automation"
    APP_ENV: str = "dev"
    APP_HOST: str = "127.0.0.1"
    APP_PORT: int = 8000
    LOG_LEVEL: str = "INFO"

    PROOFPOINT_BASE_URL: str
    PROOFPOINT_LOGIN_URL: str
    PROOFPOINT_EMAIL: str
    PROOFPOINT_PASSWORD: str
    PROOFPOINT_E_ID: int

    DOWNLOAD_DIR: str = "downloads"
    HEADLESS: bool = False
    PLAYWRIGHT_TIMEOUT_MS: int = 45000

    # Postgres is only needed by the legacy /proofpoint/run route (writes to DB).
    # The /v1/acquire route (used by the connector engine) does not touch the DB.
    # Defaults to empty strings so the worker container starts without DB env vars.
    POSTGRES_HOST: str = ""
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "ProofPoint"
    POSTGRES_USER: str = ""
    POSTGRES_PASSWORD: str = ""

    @property
    def download_path(self) -> Path:
        path = BASE_DIR / self.DOWNLOAD_DIR
        path.mkdir(parents=True, exist_ok=True)
        return path

    @property
    def postgres_dsn(self) -> str:
        return (
            f"postgresql://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )


settings = Settings()