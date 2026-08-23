'''Testes das transformações puras usadas pelo dashboard.'''

from datetime import UTC, datetime

from dashboard.api_client import DashboardData
from dashboard.presentation import (
    build_history_rows,
    build_status_rows,
    format_duration,
    format_percentage,
)


def test_formats_operational_values() -> None:
    opened_at = datetime(2026, 8, 23, 12, 0, tzinfo=UTC)
    now = datetime(2026, 8, 23, 15, 30, tzinfo=UTC)

    assert format_percentage(99.5) == '99.50%'
    assert format_percentage(None) == 'N/D'
    assert format_duration(opened_at, now) == '3h 30min'


def test_builds_status_rows_from_latest_checks(
    dashboard_data: DashboardData,
) -> None:
    rows = build_status_rows(dashboard_data)

    assert rows[0]['Integração'] == 'Inventory API'
    assert rows[0]['Status'] == 'Em recuperação'
    assert rows[1]['Integração'] == 'Billing API'
    assert rows[1]['Status'] == 'Falha'


def test_builds_recent_history(dashboard_data: DashboardData) -> None:
    rows = build_history_rows(dashboard_data)

    assert len(rows) == 2
    assert rows[0]['Status'] == 'Sucesso'
    assert rows[1]['HTTP'] == 500
