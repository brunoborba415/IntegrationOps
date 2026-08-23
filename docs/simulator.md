# Simulador de APIs

O simulador da Fase 3 executa três integrações fictícias em um processo FastAPI
isolado. Seu estado é mantido intencionalmente em memória: reiniciar o processo
restaura todas as integrações para o comportamento normal.

## Executar

Na raiz do projeto, com o ambiente virtual ativo:

```powershell
python -m uvicorn simulator.main:app --reload --port 8001
```

Acesse o Swagger do simulador em:

```text
http://127.0.0.1:8001/docs
```

## Endpoints de negócio

| Integração | Método | Endpoint |
| --- | --- | --- |
| Order API | GET | `/orders/ORD-1001` |
| Inventory API | GET | `/inventory/SKU-100234` |
| Billing API | GET | `/billing/invoices/INV-1001` |

Todas as respostas normais utilizam dados fictícios e determinísticos.

## Endpoints de controle

| Método | Endpoint | Finalidade |
| --- | --- | --- |
| GET | `/simulation/status` | Listar todos os modos ativos |
| POST | `/simulation/{integration}/mode` | Definir um modo suportado |
| POST | `/simulation/{integration}/failure` | Ativar HTTP 503 |
| POST | `/simulation/{integration}/recovery` | Restaurar HTTP 200 |
| POST | `/simulation/reset` | Restaurar todas as integrações |

Os identificadores aceitos são `order`, `inventory` e `billing`.

## Modos suportados

| Modo | Resultado |
| --- | --- |
| `normal` | HTTP 200 com o contrato esperado |
| `auth_error` | HTTP 401 |
| `invalid_payload` | HTTP 400 |
| `internal_error` | HTTP 500 |
| `unavailable` | HTTP 503 |
| `timeout` | Atraso de 10 segundos e HTTP 504 |
| `high_latency` | Atraso de 2,5 segundos e HTTP 200 |
| `invalid_json` | HTTP 200 com JSON malformado |
| `unexpected_payload` | HTTP 200 com contrato inesperado |

O atraso padrão pode ser sobrescrito com `delay_ms`, até 120 segundos.

## Fluxo principal de demonstração

Confirme que a Inventory API está saudável:

```powershell
Invoke-RestMethod http://127.0.0.1:8001/inventory/SKU-100234
```

Ative uma falha HTTP 503:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/failure
```

O recurso agora retorna HTTP 503:

```powershell
Invoke-WebRequest http://127.0.0.1:8001/inventory/SKU-100234
```

Restaure o serviço:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/recovery
```

Configure uma resposta personalizada de alta latência:

```powershell
$body = @{
  mode = 'high_latency'
  delay_ms = 3000
} | ConvertTo-Json

Invoke-RestMethod -Method Post `
  -Uri http://127.0.0.1:8001/simulation/inventory/mode `
  -ContentType 'application/json' `
  -Body $body
```
