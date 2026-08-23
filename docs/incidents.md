# Incident Rule Engine

Phase 5 automatically opens an incident when an integration reaches the
configured number of consecutive failed health checks. The recovery lifecycle
implemented in Phase 6 is documented in [recovery.md](recovery.md).

## Opening rule

```text
Newest check is FAILED
        |
        v
Count consecutive FAILED checks
        |
        v
Count reaches 3?
   |           |
   no          yes
   |           |
   stop        v
          Open incident exists?
             |          |
             yes        no
             |          |
          reuse it      create incident + OPENED event
```

The default threshold is configured through:

```env
INCIDENT_FAILURE_THRESHOLD=3
```

A successful check breaks the consecutive-failure sequence.

## Severity rules

Severity is centralized in `monitor/incident_rules.py`. The engine chooses the
highest impact present in the checks that triggered the incident.

| Severity | Conditions |
| --- | --- |
| LOW | High latency |
| MEDIUM | HTTP 400, HTTP 404, invalid JSON or unexpected payload |
| HIGH | HTTP 401, HTTP 500, HTTP 503, timeout or connection failure |

Unknown normalized errors default to MEDIUM.

## Incident contents

An automatically opened incident contains:

- a sequence-generated code such as `INC-0001`;
- integration reference;
- title and troubleshooting description;
- calculated severity;
- `OPEN` status;
- UTC opening timestamp;
- one `OPENED` timeline event.

The PostgreSQL sequence `incident_code_seq` generates codes safely under
concurrent monitor processes. A partial unique index also prevents more than
one `OPEN` incident for the same integration.

## Demonstration

Run the simulator and monitor in separate terminals. Activate Inventory failure:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/failure
```

Execute three monitor cycles:

```powershell
python -m monitor.integration_monitor --once
python -m monitor.integration_monitor --once
python -m monitor.integration_monitor --once
```

The third failure opens the incident. Additional failed cycles reuse the open
incident and do not create duplicate events.

## Validate in PostgreSQL

```sql
select
    inc.code,
    i.name as integration,
    inc.severity,
    inc.status,
    inc.opened_at,
    event.event_type,
    event.description
from incidents inc
join integrations i on i.id = inc.integration_id
join incident_events event on event.incident_id = inc.id
order by inc.opened_at desc;
```
