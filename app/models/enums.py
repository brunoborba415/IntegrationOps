'''Valores estáveis persistidos pelo domínio de gestão de incidentes.'''

from enum import StrEnum


class HealthCheckStatus(StrEnum):
    '''Resultado de uma verificação de saúde da integração.'''

    SUCCESS = 'SUCCESS'
    FAILED = 'FAILED'


class IncidentSeverity(StrEnum):
    '''Impacto operacional atribuído a um incidente.'''

    LOW = 'LOW'
    MEDIUM = 'MEDIUM'
    HIGH = 'HIGH'


class IncidentStatus(StrEnum):
    '''Estado do ciclo de vida de um incidente.'''

    OPEN = 'OPEN'
    RESOLVED = 'RESOLVED'


class IncidentEventType(StrEnum):
    '''Tipos auditáveis de evento na linha do tempo do incidente.'''

    OPENED = 'OPENED'
    RECOVERY_DETECTED = 'RECOVERY_DETECTED'
    RESOLVED = 'RESOLVED'
    ROOT_CAUSE_UPDATED = 'ROOT_CAUSE_UPDATED'
