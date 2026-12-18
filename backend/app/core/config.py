from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import computed_field
from urllib.parse import quote_plus


class Settings(BaseSettings):
    MARIADB_DATABASE: str
    MARIADB_USER: str
    MARIADB_PASSWORD: str

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @computed_field
    @property
    def DATABASE_URL(self) -> str:
        password = quote_plus(self.MARIADB_PASSWORD)

        return (
            f"mysql+pymysql://{self.MARIADB_USER}:"
            f"{password}@localhost:3306/{self.MARIADB_DATABASE}"
        )


settings = Settings()