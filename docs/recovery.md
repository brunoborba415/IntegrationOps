# Automatic Incident Recovery

Phase 6 resolves an open incident after the affected integration produces two
consecutive successful health checks.

## Recovery rule

```text
Open incident exists
        |
        v
Newest check is SUCCESS
        |
        v
Count consecutive SUCCESS checks
        |
        v
Count reaches 2?
   |           |
   no          yes
   |           |
keep OPEN      v
          set RESOLVED
          set resolved_at
          append RESOLVED event
```

The default is configurable:

```env
INCIDENT_RECOVERY_THRESHOLD=2
```

A failed check breaks the recovery sequence. The integration row is locked
during rule evaluation, so concurrent monitor processes cannot resolve or open
incidents for the same integration at the same time. The incident update and
its timeline event are committed in one database transaction.

No new database migration is required because `status`, `resolved_at` and the
`RESOLVED` event type are part of the initial schema.

## Demonstration

With an Inventory incident already open, restore the simulator:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/recovery
```

Run one monitor cycle:

```powershell
python -m monitor.integration_monitor --once
```

The incident remains `OPEN`, and the structured log reports recovery progress
as `consecutive_successes=1` and `recovery_threshold=2`.

Run the second cycle:

```powershell
python -m monitor.integration_monitor --once
```

The incident becomes `RESOLVED`, `resolved_at` is populated and one `RESOLVED`
event is appended. Further successful cycles do not create duplicate events.

## Validate in PostgreSQL

```sql
select
    inc.code,
    i.name as integration,
    inc.status,
    inc.opened_at,
    inc.resolved_at,
    event.event_type,
    event.description,
    event.created_at
from incidents inc
join integrations i on i.id = inc.integration_id
join incident_events event on event.incident_id = inc.id
order by inc.opened_at desc, event.created_at;
```
