'''Integration API response contracts.'''

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class IntegrationReference(BaseModel):
    '''Compact integration information embedded in related resources.'''

    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    endpoint: str


class IntegrationResponse(IntegrationReference):
    '''Complete monitored-integration representation.'''

    base_url: str
    active: bool
    created_at: datetime

