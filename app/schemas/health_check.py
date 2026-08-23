'''Contratos de resposta das verificações de saúde.'''

from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict

from app.models.enums import HealthCheckStatus
from app.schemas.integration import IntegrationReference


class HealthCheckResponse(BaseModel):
    '''Resultado persistido com contexto para troubleshooting.'''

    model_config = ConfigDict(from_attributes=True)

    id: int
    integration_id: int
    integration: IntegrationReference
    checked_at: datetime
    http_status: int | None
    response_time_ms: int
    status: HealthCheckStatus
    error_type: str | None
    error_message: str | None
    payload_summary: dict[str, Any] | None
