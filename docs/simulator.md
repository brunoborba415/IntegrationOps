# API Simulator

The Phase 3 simulator runs three fictitious integrations in one isolated
FastAPI process. Its state is intentionally held in memory: restarting the
process restores every integration to normal behavior.

## Run

From the project root with the virtual environment active:

```powershell
python -m uvicorn simulator.main:app --reload --port 8001
```

Open the simulator Swagger UI at:

```text
http://127.0.0.1:8001/docs
```

## Business endpoints

| Integration | Method | Endpoint |
| --- | --- | --- |
| Order API | GET | `/orders/ORD-1001` |
| Inventory API | GET | `/inventory/SKU-100234` |
| Billing API | GET | `/billing/invoices/INV-1001` |

All normal responses use deterministic, fictitious demonstration data.

## Control endpoints

| Method | Endpoint | Purpose |
| --- | --- | --- |
| GET | `/simulation/status` | List every active mode |
| POST | `/simulation/{integration}/mode` | Set any supported mode |
| POST | `/simulation/{integration}/failure` | Set HTTP 503 |
| POST | `/simulation/{integration}/recovery` | Restore HTTP 200 |
| POST | `/simulation/reset` | Restore all integrations |

Accepted integration identifiers are `order`, `inventory` and `billing`.

## Supported modes

| Mode | Result |
| --- | --- |
| `normal` | HTTP 200 with the expected contract |
| `auth_error` | HTTP 401 |
| `invalid_payload` | HTTP 400 |
| `internal_error` | HTTP 500 |
| `unavailable` | HTTP 503 |
| `timeout` | 10-second delay, then HTTP 504 |
| `high_latency` | 2.5-second delay, then HTTP 200 |
| `invalid_json` | HTTP 200 with malformed JSON |
| `unexpected_payload` | HTTP 200 with an unexpected contract |

The default delay can be overridden with `delay_ms`, up to 120 seconds.

## Main demonstration flow

Confirm that Inventory API is healthy:

```powershell
Invoke-RestMethod http://127.0.0.1:8001/inventory/SKU-100234
```

Activate an HTTP 503 failure:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/failure
```

The resource now returns HTTP 503:

```powershell
Invoke-WebRequest http://127.0.0.1:8001/inventory/SKU-100234
```

Restore the service:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/recovery
```

Configure a custom high-latency response:

```powershell
$body = @{
  mode = 'high_latency'
  delay_ms = 3000
} | ConvertTo-Json

Invoke-RestMethod -Method Post -Uri http://127.0.0.1:8001/simulation/inventory/mode -ContentType 'application/json' -Body $body
```

