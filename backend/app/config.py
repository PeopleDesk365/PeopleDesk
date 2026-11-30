from pathlib import Path

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL

# backend/app/config.py -> repo root
ENV_FILE = Path(__file__).resolve().parents[2] / ".env"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=ENV_FILE, extra="ignore")

    postgres_db: str
    postgres_user: str
    postgres_password: SecretStr
    peopledesk_app_password: SecretStr
    postgres_host: str = "localhost"
    postgres_port: int = 5432

    @property
    def owner_database_url(self) -> URL:
        return self._url(self.postgres_user, self.postgres_password)

    @property
    def app_database_url(self) -> URL:
        return self._url("peopledesk_app", self.peopledesk_app_password)

    def _url(self, user: str, password: SecretStr) -> URL:
        return URL.create(
            "postgresql+asyncpg",
            username=user,
            password=password.get_secret_value(),
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
