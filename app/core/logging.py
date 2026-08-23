'''Structured JSON logging configuration for operational processes.'''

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
    '''Serialize log records into one JSON object per line.'''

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
    '''Configure application logs once at process startup.'''
    handler = logging.StreamHandler()
    handler.setFormatter(JsonFormatter())

    root_logger = logging.getLogger()
    root_logger.handlers.clear()
    root_logger.addHandler(handler)
    root_logger.setLevel(settings.log_level)

    logging.getLogger('httpx').setLevel(logging.WARNING)
