'''Consultas agregadas para indicadores operacionais.'''

from collections.abc import Sequence
from dataclasses import dataclass

from sqlalchemy import case, func, select
from sqlalchemy.orm import Session

from app.models.enums import HealthCheckStatus, IncidentStatus
from app.models.health_check import HealthCheck
from app.models.incident import Incident
from app.models.integration import Integration


@dataclass(frozen=True, slots=True)
class HealthSummaryAggregate:
    '''Totais e latência consolidados de todas as verificações.'''

    total_checks: int
    successful_checks: int
    average_response_time_ms: float | None


@dataclass(frozen=True, slots=True)
class IncidentSummaryAggregate:
    '''Totais de incidentes e tempo médio de reparo em segundos.'''

    total: int
    open: int
    resolved: int
    mttr_seconds: float | None


@dataclass(frozen=True, slots=True)
class IntegrationHealthAggregate:
    '''Indicadores de saúde agrupados por integração.'''

    integration_id: int
    integration_name: str
    active: bool
    total_checks: int
    successful_checks: int
    average_response_time_ms: float | None
    minimum_response_time_ms: int | None
    maximum_response_time_ms: int | None


@dataclass(frozen=True, slots=True)
class IntegrationIncidentAggregate:
    '''Contagem de incidentes agrupada por integração.'''

    integration_id: int
    total: int
    open: int
    resolved: int


class MetricsRepository:
    '''Executa consultas agregadas sem materializar registros individuais.'''

    def get_health_summary(self, session: Session) -> HealthSummaryAggregate:
        '''Retorna os indicadores gerais das verificações.'''
        statement = select(
            func.count(HealthCheck.id).label('total_checks'),
            func.sum(
                case(
                    (HealthCheck.status == HealthCheckStatus.SUCCESS, 1),
                    else_=0,
                ),
            ).label('successful_checks'),
            func.avg(HealthCheck.response_time_ms).label(
                'average_response_time_ms',
            ),
        )
        row = session.execute(statement).one()
        return HealthSummaryAggregate(
            total_checks=int(row.total_checks or 0),
            successful_checks=int(row.successful_checks or 0),
            average_response_time_ms=(
                float(row.average_response_time_ms)
                if row.average_response_time_ms is not None
                else None
            ),
        )

    def get_incident_summary(
        self,
        session: Session,
    ) -> IncidentSummaryAggregate:
        '''Retorna contagens gerais e MTTR dos incidentes resolvidos.'''
        count_statement = select(
            func.count(Incident.id).label('total'),
            func.sum(
                case(
                    (Incident.status == IncidentStatus.OPEN, 1),
                    else_=0,
                ),
            ).label('open'),
            func.sum(
                case(
                    (Incident.status == IncidentStatus.RESOLVED, 1),
                    else_=0,
                ),
            ).label('resolved'),
        )
        count_row = session.execute(count_statement).one()

        mttr_statement = select(
            func.avg(Incident.resolved_at - Incident.opened_at),
        ).where(
            Incident.status == IncidentStatus.RESOLVED,
            Incident.resolved_at.is_not(None),
        )
        average_duration = session.scalar(mttr_statement)
        return IncidentSummaryAggregate(
            total=int(count_row.total or 0),
            open=int(count_row.open or 0),
            resolved=int(count_row.resolved or 0),
            mttr_seconds=(
                average_duration.total_seconds()
                if average_duration is not None
                else None
            ),
        )

    def list_health_by_integration(
        self,
        session: Session,
    ) -> Sequence[IntegrationHealthAggregate]:
        '''Retorna disponibilidade e latência agrupadas por integração.'''
        statement = (
            select(
                Integration.id.label('integration_id'),
                Integration.name.label('integration_name'),
                Integration.active,
                func.count(HealthCheck.id).label('total_checks'),
                func.sum(
                    case(
                        (HealthCheck.status == HealthCheckStatus.SUCCESS, 1),
                        else_=0,
                    ),
                ).label('successful_checks'),
                func.avg(HealthCheck.response_time_ms).label(
                    'average_response_time_ms',
                ),
                func.min(HealthCheck.response_time_ms).label(
                    'minimum_response_time_ms',
                ),
                func.max(HealthCheck.response_time_ms).label(
                    'maximum_response_time_ms',
                ),
            )
            .outerjoin(
                HealthCheck,
                HealthCheck.integration_id == Integration.id,
            )
            .group_by(Integration.id, Integration.name, Integration.active)
            .order_by(Integration.name, Integration.id)
        )
        rows = session.execute(statement).all()
        return tuple(
            IntegrationHealthAggregate(
                integration_id=int(row.integration_id),
                integration_name=row.integration_name,
                active=row.active,
                total_checks=int(row.total_checks or 0),
                successful_checks=int(row.successful_checks or 0),
                average_response_time_ms=(
                    float(row.average_response_time_ms)
                    if row.average_response_time_ms is not None
                    else None
                ),
                minimum_response_time_ms=row.minimum_response_time_ms,
                maximum_response_time_ms=row.maximum_response_time_ms,
            )
            for row in rows
        )

    def list_incidents_by_integration(
        self,
        session: Session,
    ) -> Sequence[IntegrationIncidentAggregate]:
        '''Retorna contagens de incidentes agrupadas por integração.'''
        statement = (
            select(
                Integration.id.label('integration_id'),
                func.count(Incident.id).label('total'),
                func.sum(
                    case(
                        (Incident.status == IncidentStatus.OPEN, 1),
                        else_=0,
                    ),
                ).label('open'),
                func.sum(
                    case(
                        (Incident.status == IncidentStatus.RESOLVED, 1),
                        else_=0,
                    ),
                ).label('resolved'),
            )
            .outerjoin(
                Incident,
                Incident.integration_id == Integration.id,
            )
            .group_by(Integration.id)
        )
        rows = session.execute(statement).all()
        return tuple(
            IntegrationIncidentAggregate(
                integration_id=int(row.integration_id),
                total=int(row.total or 0),
                open=int(row.open or 0),
                resolved=int(row.resolved or 0),
            )
            for row in rows
        )

