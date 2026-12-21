from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    postgres_user: str = "pipelinepilot"
    postgres_password: str
    postgres_db: str = "pipelinepilot"
    postgres_host: str = "127.0.0.1"
    postgres_port: int = 5432
    webhook_secret: str = ""
    github_token: str = ""
    allowed_repos: str = "Eshan-07/pipelinepilot"
    api_key: str = ""

    @property
    def database_url(self) -> URL:
        return URL.create(
            "postgresql+psycopg",
            username=self.postgres_user,
            password=self.postgres_password,
            host=self.postgres_host,
            port=self.postgres_port,
            database=self.postgres_db,
        )


settings = Settings()
