'''Stable values persisted by the incident management domain.'''

from enum import StrEnum


class HealthCheckStatus(StrEnum):
    '''Outcome of an integration health check.'''

    SUCCESS = 'SUCCESS'
    FAILED = 'FAILED'


class IncidentSeverity(StrEnum):
    '''Operational impact assigned to an incident.'''

    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'


class IncidentStatus(StrEnum):
    '''Lifecycle state of an incident.'''

    OPEN = 'OPEN'
    RESOLVED = 'RESOLVED'


class IncidentEventType(StrEnum):
    '''Auditable event types in the incident timeline.'''

    OPENED = 'OPENED'
    RECOVERY_DETECTED = 'RECOVERY_DETECTED'
    RESOLVED = 'RESOLVED'
    ROOT_CAUSE_UPDATED = 'ROOT_CAUSE_UPDATED'

