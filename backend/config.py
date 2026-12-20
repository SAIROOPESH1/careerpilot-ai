import secrets
from pathlib import Path
from typing import Literal

from pydantic import Field, SecretStr, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", extra="ignore", hide_input_in_errors=True
    )
    app_env: Literal["production", "demo", "test"] = "production"
    jwt_secret_key: SecretStr = SecretStr("")
    jwt_algorithm: Literal["HS256"] = "HS256"
    access_token_expire_minutes: int = Field(60, ge=5, le=1440)
    database_url: SecretStr = SecretStr("")
    mysql_host: str = "localhost"
    mysql_port: int = 3306
    mysql_database: str = "careerpilot"
    mysql_user: str = "careerpilot"
    mysql_password: SecretStr = SecretStr("")
    llm_provider: Literal["gemini", "openai", "offline"] = "gemini"
    gemini_api_key: SecretStr = SecretStr("")
    gemini_model: str = Field("", pattern=r"^[a-zA-Z0-9._-]*$")
    openai_api_key: SecretStr = SecretStr("")
    openai_model: str = Field("", pattern=r"^[a-zA-Z0-9._-]*$")
    embedding_model: str = "sentence-transformers/all-MiniLM-L6-v2"
    chroma_persist_directory: str = ".storage/chroma"
    max_agent_steps: int = Field(10, ge=1, le=20)
    llm_timeout_seconds: int = Field(15, ge=2, le=60)
    workflow_timeout_seconds: int = Field(120, ge=5, le=600)

    @model_validator(mode="after")
    def validate_config(self):
        if self.app_env != "production" and not self.jwt_secret_key.get_secret_value():
            self.jwt_secret_key = SecretStr(secrets.token_urlsafe(48))
        if len(self.jwt_secret_key.get_secret_value()) < 32:
            raise ValueError("Set a random JWT_SECRET_KEY of at least 32 characters")
        if self.app_env == "production":
            if self.database_url.get_secret_value():
                if not self.url.startswith("mysql+pymysql://"):
                    raise ValueError("Production requires mysql+pymysql")
            elif not self.mysql_password.get_secret_value():
                raise ValueError("Configure MySQL credentials")
        if self.app_env != "production":
            Path(".storage").mkdir(exist_ok=True)
        Path(self.chroma_persist_directory).parent.mkdir(parents=True, exist_ok=True)
        return self

    @property
    def url(self):
        if self.database_url.get_secret_value():
            return self.database_url.get_secret_value()
        if self.app_env != "production":
            return f"sqlite:///.storage/{self.app_env}.db"
        return URL.create(
            "mysql+pymysql",
            username=self.mysql_user,
            password=self.mysql_password.get_secret_value(),
            host=self.mysql_host,
            port=self.mysql_port,
            database=self.mysql_database,
            query={"charset": "utf8mb4"},
        )


cfg = Settings()
