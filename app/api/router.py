'''Roteador principal da API HTTP do IntegrationOps.'''

from fastapi import APIRouter

from app.api.routes import health, health_checks, incidents, integrations


api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(integrations.router)
api_router.include_router(health_checks.router)
api_router.include_router(incidents.router)
