'''Estado em memória thread-safe para simulações determinísticas.'''

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from threading import RLock


class IntegrationName(StrEnum):
    '''Identificadores aceitos pela API de controle da simulação.'''

    ORDER = 'order'
    INVENTORY = 'inventory'
    BILLING = 'billing'


class SimulationMode(StrEnum):
    '''Comportamentos que uma integração simulada pode produzir.'''

    NORMAL = 'normal'
    AUTH_ERROR = 'auth_error'
    INVALID_PAYLOAD = 'invalid_payload'
    INTERNAL_ERROR = 'internal_error'
    UNAVAILABLE = 'unavailable'
    TIMEOUT = 'timeout'
    HIGH_LATENCY = 'high_latency'
    INVALID_JSON = 'invalid_json'
    UNEXPECTED_PAYLOAD = 'unexpected_payload'


DEFAULT_DELAY_MS = {
    SimulationMode.TIMEOUT: 10_000,
    SimulationMode.HIGH_LATENCY: 2_500,
}


@dataclass(frozen=True, slots=True)
class SimulationState:
    '''Comportamento atual de uma integração simulada.'''

    integration: IntegrationName
    mode: SimulationMode
    delay_ms: int
    updated_at: datetime


class SimulationRegistry:
    '''Armazena estados configuráveis independentes para as APIs simuladas.'''

    def __init__(self) -> None:
        self._lock = RLock()
        self._states: dict[IntegrationName, SimulationState] = {}
        self.reset()

    def get(self, integration: IntegrationName) -> SimulationState:
        '''Retorna um snapshot imutável de uma integração.'''
        with self._lock:
            return self._states[integration]

    def set(
        self,
        integration: IntegrationName,
        mode: SimulationMode,
        delay_ms: int | None = None,
    ) -> SimulationState:
        '''Substitui atomicamente o comportamento de uma integração.'''
        resolved_delay = (
            DEFAULT_DELAY_MS.get(mode, 0)
            if delay_ms is None
            else delay_ms
        )
        state = SimulationState(
            integration=integration,
            mode=mode,
            delay_ms=resolved_delay,
            updated_at=datetime.now(UTC),
        )
        with self._lock:
            self._states[integration] = state
        return state

    def all(self) -> tuple[SimulationState, ...]:
        '''Retorna os estados em ordem estável para visibilidade operacional.'''
        with self._lock:
            return tuple(
                self._states[integration]
                for integration in IntegrationName
            )

    def reset(self) -> tuple[SimulationState, ...]:
        '''Restaura todas as integrações para o comportamento normal.'''
        now = datetime.now(UTC)
        with self._lock:
            self._states = {
                integration: SimulationState(
                    integration=integration,
                    mode=SimulationMode.NORMAL,
                    delay_ms=0,
                    updated_at=now,
                )
                for integration in IntegrationName
            }
            return self.all()


simulation_registry = SimulationRegistry()
