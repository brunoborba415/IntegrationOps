'''Ponto de entrada da aplicação FastAPI.'''

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    '''Cria a aplicação da API sem inicializar recursos externos.'''
    configure_logging()
    application = FastAPI(
        title=settings.app_name,
        description='Plataforma de monitoramento de APIs e gestão de incidentes.',
        version='0.3.0',
        debug=settings.app_debug,
    )
    application.include_router(api_router)
    return application


app = create_app()
