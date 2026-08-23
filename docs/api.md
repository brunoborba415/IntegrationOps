# Query API

Phase 7 exposes IntegrationOps operational data through a read-only FastAPI
application backed by PostgreSQL.

## Run

With `DATABASE_URL` configured in `.env`:

```powershell
python -m uvicorn app.main:app --reload
```

Open the interactive documentation:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Endpoints

| Method | Path | Description |
| --- | --- | --- |
| GET | `/health` | Check API and PostgreSQL readiness |
| GET | `/integrations` | List monitored integrations |
| GET | `/health-checks` | List monitoring history |
| GET | `/incidents` | List operational incidents |
| GET | `/incidents/{id}` | Get one incident and its timeline |

`GET /metrics` is intentionally reserved for Phase 8.

## Pagination

Collection endpoints accept `limit` from 1 to 100 and a zero-based `offset`.
They return:

```json
{
  items: [],
  total: 0,
  limit: 50,
  offset: 0
}
```

`total` represents all records matching the filters, not only the current
page.

## Filters

### Integrations

```text
/integrations?active=true
```

### Health checks

```text
/health-checks?integration=Inventory
/health-checks?status=FAILED
/health-checks?checked_from=2026-08-23T00:00:00Z
/health-checks?checked_to=2026-08-23T23:59:59Z
```

The integration filter is case-insensitive and supports partial names. Time
filters use ISO 8601. `checked_from` cannot be later than `checked_to`.

### Incidents

```text
/incidents?status=OPEN
/incidents?severity=HIGH
/incidents?integration=Inventory
/incidents?status=RESOLVED&severity=HIGH
```

Supported enum values are published by Swagger.

## Error responses

| HTTP | Meaning |
| --- | --- |
| 404 | Incident or endpoint does not exist |
| 422 | Query parameter failed validation |
| 503 | PostgreSQL is temporarily unavailable |

Database failures are logged with their exception context, while the HTTP
response avoids exposing credentials or internal connection details.

