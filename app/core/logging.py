'''Configuração de logs JSON estruturados para processos operacionais.'''

import json
import logging
from datetime import UTC, datetime
from typing import Any

from app.core.config import settings


STRUCTURED_FIELDS = (
    'integration',
    'endpoint',
    'http_status',
    'response_time_ms',
    'status',
    'error_type',
    'record_id',
    'integration_count',
    'interval_seconds',
    'incident_code',
    'severity',
    'consecutive_failures',
    'consecutive_successes',
    'failure_threshold',
    'recovery_threshold',
    'duplicate_prevented',
)


class JsonFormatter(logging.Formatter):
    '''Serializa cada registro de log em um objeto JSON por linha.'''

    def format(self, record: logging.LogRecord) -> str:
        payload: dict[str, Any] = {
            'timestamp': datetime.fromtimestamp(
                record.created,
                tz=UTC,
            ).isoformat(),
            'level': record.levelname,
            'logger': record.name,
            'message': record.getMessage(),
        }
        for field in STRUCTURED_FIELDS:
            value = getattr(record, field, None)
            if value is not None:
                payload[field] = value

        if record.exc_info:
            payload['exception'] = self.formatException(record.exc_info)

        return json.dumps(
            payload,
            ensure_ascii=False,
            default=str,
        )


def configure_logging() -> None:
    '''Configura os logs uma vez na inicialização do processo.'''
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(settings.log_level)

    logging.getLogger('httpx').setLevel(logging.WARNING)
