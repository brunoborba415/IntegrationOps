'''Configurações da aplicação baseadas em variáveis de ambiente.'''

from functools import lru_cache
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    '''Configurações validadas carregadas do ambiente ou do arquivo .env.'''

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
    dashboard_api_url: str = 'http://127.0.0.1:8000'

    database_url: str = (
        'postgresql+psycopg://integrationops:change_me@localhost:5432/integrationops'
    )
    database_echo: bool = False
    simulator_base_url: str = 'http://127.0.0.1:8001'
    monitor_interval_seconds: int = Field(default=60, gt=0)
    request_timeout_seconds: float = Field(default=5.0, gt=0)
    monitor_latency_threshold_ms: int = Field(default=2_000, gt=0)
    incident_failure_threshold: int = Field(default=3, gt=0)
    incident_recovery_threshold: int = Field(default=2, gt=0)
    log_level: Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'] = 'INFO'


@lru_cache
def get_settings() -> Settings:
    '''Retorna uma instância de configuração para o processo.'''
    return Settings()


settings = get_settings()
