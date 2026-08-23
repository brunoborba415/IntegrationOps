'''FastAPI application entry point.'''

from fastapi import FastAPI

from app.core.config import settings


def create_app() -> FastAPI:
    '''Create the API application without initializing external resources.'''
    return FastAPI(
        title=settings.app_name,
        description='API monitoring and incident management platform.',
        version='0.1.0',
        debug=settings.app_debug,
    )


app = create_app()

