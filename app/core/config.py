'''Environment-based application settings.'''

from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    '''Validated settings loaded from environment variables or a local .env file.'''

    model_config = SettingsConfigDict(
        env_file='.env',
        env_file_encoding='utf-8',
        extra='ignore',
    )

    app_name: str = 'IntegrationOps'
    app_environment: Literal['development', 'test', 'production'] = 'development'
    app_debug: bool = False
    api_host: str = '0.0.0.0'
    api_port: int = 8000

    database_url: str = (
        'postgresql+psycopg://integrationops:change_me@localhost:5432/integrationops'
    )
    database_echo: bool = False
    monitor_interval_seconds: int = 60
    request_timeout_seconds: float = 5.0


@lru_cache
def get_settings() -> Settings:
    '''Return one settings instance for the application process.'''
    return Settings()


settings = get_settings()
