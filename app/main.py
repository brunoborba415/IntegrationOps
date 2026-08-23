'''FastAPI application entry point.'''

from fastapi import FastAPI

from app.api.router import api_router
from app.core.config import settings
from app.core.logging import configure_logging


def create_app() -> FastAPI:
    '''Create the API application without initializing external resources.'''
    configure_logging()
    application = FastAPI(
        title=settings.app_name,
        description='API monitoring and incident management platform.',
        version='0.2.0',
        debug=settings.app_debug,
    )
    application.include_router(api_router)
    return application


app = create_app()
