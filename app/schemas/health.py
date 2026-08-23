'''Application health response contract.'''

from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class HealthResponse(BaseModel):
    '''API and database readiness status.'''

    status: Literal['healthy']
    application: str
    environment: str
    database: Literal['connected']
    timestamp: datetime

