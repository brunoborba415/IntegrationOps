# Monitor de integrações

O monitor verifica as integrações ativas, classifica falhas e armazena cada
resultado no PostgreSQL. Após a persistência, o motor de regras avalia o novo
histórico da integração.

## Pré-requisitos

- PostgreSQL atualizado com `python -m alembic upgrade head`.
- Simulador de APIs em execução na `SIMULATOR_BASE_URL` configurada.
- Ambiente virtual do projeto ativo.

Inicie o simulador em um terminal:

```powershell
python -m uvicorn simulator.main:app --reload --port 8001
```

## Configuração

```env
SIMULATOR_BASE_URL=http://127.0.0.1:8001
MONITOR_INTERVAL_SECONDS=60
REQUEST_TIMEOUT_SECONDS=5.0
MONITOR_LATENCY_THRESHOLD_MS=2000
LOG_LEVEL=INFO
```

Em cada inicialização, o monitor sincroniza Order, Inventory e Billing pelos
nomes únicos. Registros existentes são atualizados, sem duplicação.

## Executar um ciclo

```powershell
python -m monitor.integration_monitor --once
```

Esse modo é útil para validações, demonstrações e troubleshooting manual.

## Executar continuamente

```powershell
python -m monitor.integration_monitor
```

Quando necessário, sobrescreva o intervalo configurado:

```powershell
python -m monitor.integration_monitor --interval-seconds 15
```

Use `Ctrl+C` para encerrar o processo de forma controlada.

## Classificação de falhas

| Condição | Tipo de erro armazenado |
| --- | --- |
| HTTP 400 | `INVALID_PAYLOAD` |
| HTTP 401 | `AUTHENTICATION_ERROR` |
| HTTP 404 | `ENDPOINT_NOT_FOUND` |
| HTTP 500 | `INTERNAL_SERVER_ERROR` |
| HTTP 503 | `SERVICE_UNAVAILABLE` |
| Outra resposta não 2xx | `HTTP_ERROR` |
| Timeout do cliente | `TIMEOUT` |
| Falha de conexão | `CONNECTION_ERROR` |
| Outra falha de requisição HTTPX | `REQUEST_ERROR` |
| JSON malformado | `INVALID_JSON` |
| Campos ausentes ou inesperados | `UNEXPECTED_PAYLOAD` |
| Resposta acima do limite de latência | `HIGH_LATENCY` |

Alta latência é armazenada como `FAILED`, permitindo que ocorrências repetidas
abram um incidente de severidade `LOW`.

## Dados persistidos

Cada execução armazena:

- referência da integração;
- timestamp UTC da verificação;
- status HTTP quando uma resposta foi recebida;
- tempo de resposta em milissegundos;
- `SUCCESS` ou `FAILED`;
- tipo de erro e mensagem para troubleshooting;
- resumo sanitizado do payload quando necessário.

Os resumos contêm somente metadados estruturais, como chaves, quantidade de
itens, tipo de conteúdo e tamanho do corpo. Valores completos e credenciais
nunca são persistidos.

## Logs estruturados

O monitor grava um objeto JSON por linha com timestamp, nível, logger, mensagem,
integração, endpoint, status HTTP, tempo de resposta, resultado, tipo de erro e
ID persistido. Exceções incluem o stack trace na propriedade `exception`.

## Validar no PostgreSQL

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
