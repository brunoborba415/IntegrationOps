# Integration Monitor

The Phase 4 monitor checks active integrations, classifies failures and stores
every result in PostgreSQL. Incident creation is intentionally deferred to
Phase 5.

## Prerequisites

- PostgreSQL migrated to `20260823_01 (head)`.
- API simulator running at the configured `SIMULATOR_BASE_URL`.
- Project virtual environment active.

Start the simulator in one terminal:

```powershell
python -m uvicorn simulator.main:app --reload --port 8001
```

## Configuration

```env
SIMULATOR_BASE_URL=http://127.0.0.1:8001
MONITOR_INTERVAL_SECONDS=60
REQUEST_TIMEOUT_SECONDS=5.0
MONITOR_LATENCY_THRESHOLD_MS=2000
LOG_LEVEL=INFO
```

On every startup cycle, the monitor synchronizes Order, Inventory and Billing
by their unique names. Existing rows are updated instead of duplicated.

## Run one cycle

```powershell
python -m monitor.integration_monitor --once
```

This is useful for validation, demonstrations and manual troubleshooting.

## Run continuously

```powershell
python -m monitor.integration_monitor
```

Override the configured interval when needed:

```powershell
python -m monitor.integration_monitor --interval-seconds 15
```

Use `Ctrl+C` to stop the process gracefully.

## Failure classification

| Condition | Stored error type |
| --- | --- |
| HTTP 400 | `INVALID_PAYLOAD` |
| HTTP 401 | `AUTHENTICATION_ERROR` |
| HTTP 404 | `ENDPOINT_NOT_FOUND` |
| HTTP 500 | `INTERNAL_SERVER_ERROR` |
| HTTP 503 | `SERVICE_UNAVAILABLE` |
| Other non-2xx response | `HTTP_ERROR` |
| Client timeout | `TIMEOUT` |
| Connection failure | `CONNECTION_ERROR` |
| Other HTTPX request failure | `REQUEST_ERROR` |
| Malformed JSON | `INVALID_JSON` |
| Missing or unexpected fields | `UNEXPECTED_PAYLOAD` |
| Response above latency threshold | `HIGH_LATENCY` |

High latency is stored as `FAILED` so the Phase 5 engine can eventually open a
LOW-severity incident after repeated occurrences.

## Persisted data

Each execution stores:

- integration reference;
- UTC check timestamp;
- HTTP status when a response was received;
- response time in milliseconds;
- `SUCCESS` or `FAILED`;
- error type and troubleshooting message;
- sanitized payload summary when required.

Payload summaries contain only structural metadata such as keys, item count,
content type and body size. Full values and credentials are never persisted.

## Structured logs

The monitor writes one JSON object per line with timestamp, level, logger,
message, integration, endpoint, HTTP status, response time, result, error type
and persisted record ID. Exceptions include their stack trace in the
`exception` property.

## Validate in PostgreSQL

```sql
select
    i.name,
    h.checked_at,
    h.http_status,
    h.response_time_ms,
    h.status,
    h.error_type
from health_checks h
join integrations i on i.id = h.integration_id
order by h.checked_at desc
limit 20;
```

