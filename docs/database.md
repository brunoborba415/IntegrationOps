# Database Model

IntegrationOps uses PostgreSQL through SQLAlchemy 2. Schema changes are
versioned with Alembic; application startup must not create tables implicitly.

## Entity relationship diagram

```mermaid
erDiagram
    integrations ||--o{ health_checks : produces
    integrations ||--o{ incidents : has
    incidents ||--o{ incident_events : records

    integrations {
        bigint id PK
        varchar name UK
        varchar base_url
        varchar endpoint
        boolean active
        timestamptz created_at
    }

    health_checks {
        bigint id PK
        bigint integration_id FK
        timestamptz checked_at
        smallint http_status
        integer response_time_ms
        health_check_status status
        varchar error_type
        text error_message
        jsonb payload_summary
    }

    incidents {
        bigint id PK
        varchar code UK
        bigint integration_id FK
        varchar title
        text description
        incident_severity severity
        incident_status status
        timestamptz opened_at
        timestamptz resolved_at
        text root_cause
    }

    incident_events {
        bigint id PK
        bigint incident_id FK
        incident_event_type event_type
        text description
        timestamptz created_at
    }
```

## Design decisions

- IDs use PostgreSQL identity columns and timestamps include timezone.
- Integrations are deactivated through `active`; foreign keys restrict hard
  deletion so operational history cannot be removed accidentally.
- Incident events are subordinate audit records and use cascade deletion only
  if their parent incident is explicitly removed.
- `payload_summary` uses JSONB and must contain only sanitized troubleshooting
  context, never credentials or full sensitive payloads.
- A partial unique index allows only one `OPEN` incident per integration.
- A PostgreSQL sequence generates concurrency-safe human-readable incident
  codes.
- Composite indexes cover the planned filters and chronological queries.

## Applying migrations

Configure `DATABASE_URL` in a local `.env`, create the empty PostgreSQL
database, then run:

```powershell
python -m alembic upgrade head
python -m alembic current
```

Generate the SQL without connecting to PostgreSQL:

```powershell
python -m alembic upgrade head --sql
```

Rollback the initial schema:

```powershell
python -m alembic downgrade base
```
