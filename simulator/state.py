'''Thread-safe in-memory state for deterministic API simulations.'''

from dataclasses import dataclass
from datetime import UTC, datetime
from enum import StrEnum
from threading import RLock


class IntegrationName(StrEnum):
    '''Identifiers accepted by the simulation control API.'''

    ORDER = 'order'
    INVENTORY = 'inventory'
    BILLING = 'billing'


class SimulationMode(StrEnum):
    '''Behaviors that a simulated integration can produce.'''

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
    '''Current behavior of one simulated integration.'''

    integration: IntegrationName
    mode: SimulationMode
    delay_ms: int
    updated_at: datetime


class SimulationRegistry:
    '''Store independently configurable state for all simulated APIs.'''

    def __init__(self) -> None:
        self._lock = RLock()
        self._states: dict[IntegrationName, SimulationState] = {}
        self.reset()

    def get(self, integration: IntegrationName) -> SimulationState:
        '''Return an immutable snapshot for one integration.'''
        with self._lock:
            return self._states[integration]

    def set(
        self,
        integration: IntegrationName,
        mode: SimulationMode,
        delay_ms: int | None = None,
    ) -> SimulationState:
        '''Replace an integration behavior atomically.'''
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
        '''Return states in a stable order for operational visibility.'''
        with self._lock:
            return tuple(
                self._states[integration]
                for integration in IntegrationName
            )

    def reset(self) -> tuple[SimulationState, ...]:
        '''Restore every integration to normal behavior.'''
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

