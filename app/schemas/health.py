'''Contrato da resposta de saúde da aplicação.'''

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    '''Estado de disponibilidade da API e do banco de dados.'''

    status: Literal['healthy']
    application: str
    environment: str
    database: Literal['connected']
    timestamp: datetime
