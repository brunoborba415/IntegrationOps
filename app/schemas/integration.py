'''Contratos de resposta das integrações.'''

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IntegrationReference(BaseModel):
    '''Informações resumidas da integração em recursos relacionados.'''

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    endpoint: str


class IntegrationResponse(IntegrationReference):
    '''Representação completa de uma integração monitorada.'''

    base_url: str
    active: bool
    created_at: datetime
