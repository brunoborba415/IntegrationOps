# IntegrationOps

**API Monitoring & Incident Management**

Plataforma que simula integrações corporativas, monitora APIs REST,
registra evidências operacionais e automatiza o ciclo de vida de incidentes.

> Status: projeto concluído.
> Todos os dados e cenários utilizados são fictícios.

## Sobre o projeto

O IntegrationOps representa um ambiente corporativo com sistemas de pedidos,
estoque e faturamento integrados por APIs. Um processo de monitoramento consulta
essas integrações periodicamente, classifica falhas, persiste o histórico e
aciona regras automáticas de incidente e recuperação.

O projeto demonstra competências em análise de sistemas, Python, SQL, APIs
REST, integrações, troubleshooting, suporte N2/N3, monitoramento, gestão de
incidentes, automação, testes e documentação técnica.

## Problema

Integrações entre sistemas podem falhar por indisponibilidade, timeout,
autenticação, contratos inválidos ou degradação de latência. Sem observabilidade
centralizada, o suporte precisa correlacionar logs e respostas manualmente,
demora para reconhecer incidentes recorrentes e não possui indicadores
confiáveis para avaliar disponibilidade e tempo de recuperação.

## Solução

O IntegrationOps centraliza esse fluxo:

1. APIs simuladas reproduzem respostas saudáveis e falhas controladas.
2. O monitor executa health checks e registra contexto para troubleshooting.
3. O motor abre um incidente após três falhas consecutivas.
4. Incidentes duplicados são bloqueados por regra e integridade no PostgreSQL.
5. Duas verificações bem-sucedidas resolvem automaticamente o incidente.
6. FastAPI expõe histórico, incidentes e métricas operacionais.
7. Streamlit apresenta uma visão corporativa do ambiente.
8. Postman e Docker Compose tornam o cenário reproduzível.

## Arquitetura

```mermaid
flowchart LR
    Operator[Operador N2/N3]
    Postman[Postman]

    subgraph IntegrationOps
        Simulator[Order / Inventory / Billing APIs]
        Monitor[Integration Monitor]
        Rules[Incident Rule Engine]
        Database[(PostgreSQL)]
        Backend[FastAPI]
        Dashboard[Streamlit]
    end

    Operator --> Dashboard
    Operator --> Postman
    Postman --> Backend
    Postman --> Simulator
    Monitor --> Simulator
    Monitor --> Rules
    Monitor --> Database
    Rules --> Database
    Backend --> Database
    Dashboard --> Backend
```

O código segue um monólito modular com processos independentes. O dashboard
consome a FastAPI e não acessa o banco diretamente. Repositórios isolam as
consultas SQLAlchemy, enquanto schemas Pydantic mantêm os contratos HTTP
explícitos.

Veja os fluxos de sequência e implantação em
[docs/architecture.md](docs/architecture.md).

## Tecnologias

| Área | Tecnologias |
| --- | --- |
| Linguagem | Python 3.12+ |
| API | FastAPI, Pydantic, Uvicorn |
| Persistência | PostgreSQL, SQLAlchemy 2, Alembic, Psycopg 3 |
| Integrações | HTTPX |
| Dashboard | Streamlit, Pandas |
| Testes | Pytest, FastAPI TestClient, Streamlit AppTest |
| Infraestrutura | Docker, Docker Compose |
| Testes manuais | Postman Collection v2.1 |
| Versionamento | Git |

## Funcionalidades

- APIs fictícias de Order, Inventory e Billing.
- Modos de simulação para HTTP 400, 401, 500, 503, timeout, JSON inválido,
  payload inesperado e alta latência.
- Monitoramento periódico configurável.
- Registro de status HTTP, latência, timestamp e mensagens de troubleshooting.
- Payload resumido sem armazenar informações sensíveis completas.
- Logging estruturado em vez de `print()`.
- Abertura e resolução automáticas de incidentes.
- Linha do tempo auditável em `incident_events`.
- Paginação e filtros na API de consulta.
- Disponibilidade, MTTR, incidentes e latência por integração.
- Dashboard corporativo com tratamento de indisponibilidade da API.
- Testes unitários e de integração sem dependência de serviços externos.
- Ambiente completo executável com Docker Compose.
- Collection Postman com testes pós-resposta e variáveis locais.

## APIs simuladas

| Integração | Endpoint saudável | Responsabilidade |
| --- | --- | --- |
| Order API | `GET /orders/ORD-1001` | Processamento de pedidos |
| Inventory API | `GET /inventory/SKU-100234` | Consulta de estoque |
| Billing API | `GET /billing/invoices/INV-1001` | Faturamento |

O estado das simulações fica somente em memória. Reiniciar o simulador restaura
as três integrações para o modo normal.

## Modelo de dados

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
        enum status
        varchar error_type
        text error_message
        jsonb payload_summary
    }

    incidents {
        bigint id PK
        varchar code UK
        bigint integration_id FK
        text description
        enum severity
        enum status
        timestamptz opened_at
        timestamptz resolved_at
        text root_cause
    }

    incident_events {
        bigint id PK
        bigint incident_id FK
        enum event_type
        text description
        timestamptz created_at
    }
```

O schema possui índices para consultas cronológicas e filtros operacionais,
constraints de integridade e um índice único parcial que permite apenas um
incidente `OPEN` por integração. Consulte [docs/database.md](docs/database.md).

## Regras de incidente

### Abertura

Três verificações `FAILED` consecutivas abrem um incidente e registram um evento
`OPENED`. Se já existir incidente aberto para a integração, nenhum duplicado é
criado.

### Recuperação

Duas verificações `SUCCESS` consecutivas alteram o incidente para `RESOLVED`,
preenchem `resolved_at` e registram o evento `RESOLVED` na mesma transação.

### Severidade

| Severidade | Condições iniciais |
| --- | --- |
| `LOW` | Alta latência |
| `MEDIUM` | HTTP 400, HTTP 404, JSON inválido ou payload inesperado |
| `HIGH` | HTTP 401, HTTP 500, HTTP 503, timeout ou falha de conexão |

Os limites e o mapeamento de severidade ficam centralizados e podem evoluir sem
espalhar condições pelo código.

## Métricas

- **Disponibilidade:** verificações `SUCCESS` divididas pelo total.
- **MTTR:** média de `resolved_at - opened_at` dos incidentes resolvidos.
- **Incidentes:** total, abertos e resolvidos, geral e por integração.
- **Latência:** média, mínimo e máximo por integração.

As agregações são executadas no PostgreSQL. Ausência de amostra é representada
por `null`, sem criar percentuais artificiais.

## Endpoints da API

| Método | Endpoint | Finalidade |
| --- | --- | --- |
| GET | `/health` | Saúde da API e conexão com PostgreSQL |
| GET | `/integrations` | Integrações com filtro por estado ativo |
| GET | `/health-checks` | Histórico com filtros de integração, status e período |
| GET | `/incidents` | Incidentes por status, severidade e integração |
| GET | `/incidents/{id}` | Detalhes e linha do tempo do incidente |
| GET | `/metrics` | Indicadores consolidados e por integração |

As coleções possuem `limit` e `offset`. A documentação Swagger fica disponível
em `http://localhost:8000/docs`.

Controles principais do simulador:

| Método | Endpoint | Finalidade |
| --- | --- | --- |
| GET | `/simulation/status` | Consultar todos os modos ativos |
| POST | `/simulation/{integration}/failure` | Ativar HTTP 503 |
| POST | `/simulation/{integration}/recovery` | Restaurar HTTP 200 |
| POST | `/simulation/{integration}/mode` | Configurar um modo específico |
| POST | `/simulation/reset` | Restaurar todas as APIs |

## Dashboard

O dashboard apresenta:

- disponibilidade do sistema;
- incidentes abertos;
- MTTR;
- tempo médio de resposta;
- status e última verificação das integrações;
- incidentes ativos e duração;
- incidentes e disponibilidade por integração;
- histórico recente de health checks.

A interface utiliza uma paleta discreta e informa de maneira orientativa quando
a FastAPI está indisponível. Detalhes estão em
[docs/dashboard.md](docs/dashboard.md).

## Estrutura do projeto

```text
integrationops/
├── app/
│   ├── api/routes/
│   ├── core/
│   ├── database/
│   ├── models/
│   ├── repositories/
│   ├── schemas/
│   ├── services/
│   └── main.py
├── dashboard/
├── docker/
├── docs/
├── migrations/versions/
├── monitor/
├── postman/
├── simulator/
├── tests/
│   ├── integration/
│   └── unit/
├── .env.example
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── requirements-dev.txt
```

## Como executar

### Opção recomendada: Docker Compose

Pré-requisitos: Git e Docker Desktop.

```powershell
git clone <url-do-repositorio>
cd integrationops

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}

docker compose up --build
```

Serviços disponíveis:

- API e Swagger: `http://localhost:8000/docs`
- Simulador e Swagger: `http://localhost:8001/docs`
- Dashboard: `http://localhost:8501`
- PostgreSQL: `localhost:5432`

As migrations são aplicadas automaticamente pelo backend. Para acompanhar o
monitor:

```powershell
docker compose logs -f monitor
```

Para parar preservando o volume PostgreSQL:

```powershell
docker compose down
```

### Execução manual no VS Code

Pré-requisitos: Python 3.12+ e PostgreSQL acessível, local ou Supabase.

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt

if (-not (Test-Path .env)) {
    Copy-Item .env.example .env
}

python -m alembic upgrade head
```

Depois execute em terminais separados:

```powershell
python -m uvicorn app.main:app --reload
python -m uvicorn simulator.main:app --reload --port 8001
python -m monitor.integration_monitor
python -m streamlit run dashboard/app.py
```

No VS Code, selecione `.venv\Scripts\python.exe` pelo comando
**Python: Select Interpreter**.

## Configuração

As configurações são carregadas do ambiente ou de `.env`. Valores importantes:

| Variável | Padrão | Finalidade |
| --- | --- | --- |
| `DATABASE_URL` | PostgreSQL local | Conexão da execução manual |
| `DOCKER_DATABASE_URL` | Host `postgres` | Conexão interna do Compose |
| `SIMULATOR_BASE_URL` | `http://127.0.0.1:8001` | Base monitorada |
| `MONITOR_INTERVAL_SECONDS` | `60` | Intervalo entre ciclos |
| `REQUEST_TIMEOUT_SECONDS` | `5.0` | Timeout HTTP |
| `MONITOR_LATENCY_THRESHOLD_MS` | `2000` | Limite de latência |
| `INCIDENT_FAILURE_THRESHOLD` | `3` | Falhas para abertura |
| `INCIDENT_RECOVERY_THRESHOLD` | `2` | Sucessos para resolução |
| `LOG_LEVEL` | `INFO` | Nível de logging |

Nunca versione `.env`. O repositório contém apenas `.env.example` com valores
fictícios. Para Supabase, utilize a URI PostgreSQL fornecida pelo projeto e
codifique caracteres especiais da senha na URL.

## Testes

A suíte atual possui 20 testes unitários e de integração. Ela valida o monitor,
timeouts, HTTP 500, regras de incidente, recuperação, métricas, contratos
FastAPI e renderização Streamlit sem acessar PostgreSQL ou Supabase.

```powershell
python -m pytest
```

Execução por grupo:

```powershell
python -m pytest tests/unit
python -m pytest tests/integration
```

Consulte [docs/testing.md](docs/testing.md) para a matriz de cobertura.

## Cenário de demonstração

Para reduzir o tempo da apresentação, configure:

```dotenv
MONITOR_INTERVAL_SECONDS=5
```

1. Confirme que Inventory responde normalmente.
2. Ative a falha:

```powershell
Invoke-RestMethod -Method Post http://localhost:8001/simulation/inventory/failure
```

3. Observe três health checks `FAILED` e a abertura de `INC-0001`.
4. Consulte o incidente no dashboard, Swagger ou Postman.
5. Restaure o serviço:

```powershell
Invoke-RestMethod -Method Post http://localhost:8001/simulation/inventory/recovery
```

6. Observe dois health checks `SUCCESS` e a resolução automática.
7. Consulte o evento `RESOLVED` e a atualização das métricas.

A collection pronta para essa apresentação está em
[postman/IntegrationOps.postman_collection.json](postman/IntegrationOps.postman_collection.json).

## Troubleshooting rápido

| Sintoma | Verificação recomendada |
| --- | --- |
| `/health` retorna 503 | Validar `DATABASE_URL`, disponibilidade do PostgreSQL e migrations |
| Monitor não registra checks | Validar `SIMULATOR_BASE_URL` e integrações ativas |
| Erro `No module named psycopg` | Reinstalar `requirements-dev.txt` no interpretador selecionado |
| Dashboard informa API indisponível | Iniciar FastAPI e validar `DASHBOARD_API_URL` |
| Porta Docker ocupada | Alterar `POSTGRES_PORT`, `API_PORT`, `SIMULATOR_PORT` ou `DASHBOARD_PORT` |

Os logs preservam integração, endpoint, HTTP status, latência, tipo de erro e
código do incidente para apoiar análise N2/N3.

## Documentação técnica

O índice completo está em [docs/README.md](docs/README.md). Os principais guias
cobrem arquitetura, banco, simulador, monitor, incidentes, recuperação, API,
métricas, dashboard, testes, Docker e Postman.

O workflow em `.github/workflows/tests.yml` executa os testes automaticamente
em Python 3.12 e 3.14 a cada push ou pull request para `main`.

## Melhorias futuras

- Autenticação e autorização por perfis.
- Agendamento distribuído com fila ou scheduler dedicado.
- Notificações por e-mail, Slack ou Microsoft Teams.
- Métricas com janelas temporais e exportação Prometheus.
- OpenTelemetry para traces distribuídos.
- Políticas de retry e circuit breaker configuráveis.
- Interface para análise e atualização de causa raiz.
- Estender a CI com build, scan e publicação da imagem Docker.
- Deploy em ambiente cloud e banco gerenciado.
- Testes end-to-end com PostgreSQL efêmero.

## Roadmap

As fases de arquitetura, banco, simuladores, monitor, incidentes, recuperação,
API, métricas, dashboard, testes, Docker, Postman e documentação estão
concluídas.
