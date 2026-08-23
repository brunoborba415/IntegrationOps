# Arquitetura do IntegrationOps

O IntegrationOps é um monólito modular executado em processos independentes.
Os componentes compartilham contratos e persistência, mas possuem pontos de
entrada próprios. Essa escolha mantém a demonstração simples e permite separar
serviços no futuro sem duplicar as regras de domínio.

## Visão de contexto

```mermaid
flowchart LR
    Operator[Operador N2/N3]
    Postman[Postman]

    subgraph IntegrationOps
        Simulator[APIs simuladas]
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

O dashboard não acessa o PostgreSQL diretamente. Ele consome os contratos da
FastAPI, preservando uma única camada de consulta e tratamento de erros.

## Fluxo de incidente

```mermaid
sequenceDiagram
    actor Operator as Operador
    participant Simulator as Inventory API
    participant Monitor as Integration Monitor
    participant Rules as Rule Engine
    participant DB as PostgreSQL
    participant API as FastAPI
    participant UI as Streamlit

    Operator->>Simulator: Ativar HTTP 503
    loop Três verificações
        Monitor->>Simulator: GET /inventory/SKU-100234
        Simulator-->>Monitor: HTTP 503
        Monitor->>DB: Persistir health check FAILED
        Monitor->>Rules: Avaliar sequência
    end
    Rules->>DB: Criar INC-0001 e evento OPENED
    UI->>API: Consultar incidentes e métricas
    API->>DB: Executar consultas
    DB-->>API: Snapshot operacional
    API-->>UI: Resposta validada
    Operator->>Simulator: Restaurar HTTP 200
    loop Duas verificações
        Monitor->>Simulator: GET /inventory/SKU-100234
        Simulator-->>Monitor: HTTP 200
        Monitor->>DB: Persistir health check SUCCESS
        Monitor->>Rules: Avaliar recuperação
    end
    Rules->>DB: Resolver incidente e registrar RESOLVED
```

## Camadas do código

| Camada | Responsabilidade |
| --- | --- |
| `app/api` | Rotas, parâmetros e respostas HTTP |
| `app/schemas` | Contratos Pydantic de entrada e saída |
| `app/services` | Composição de casos de uso e métricas |
| `app/repositories` | Consultas e comandos SQLAlchemy |
| `app/models` | Entidades e integridade do domínio |
| `app/database` | Engine e ciclo de vida das sessões |
| `monitor` | Verificação HTTP e regras de incidente |
| `simulator` | Cenários controlados das APIs externas |
| `dashboard` | Apresentação operacional via FastAPI |

## Processos no Docker Compose

```mermaid
flowchart TB
    subgraph Docker Compose
        DB[(postgres)]
        API[backend :8000]
        SIM[simulator :8001]
        MON[monitor]
        UI[dashboard :8501]
    end

    API --> DB
    MON --> DB
    MON --> SIM
    UI --> API
```

O PostgreSQL possui volume persistente. O backend aguarda o banco ficar
saudável, aplica as migrations e inicia a API. Monitor e dashboard aguardam as
dependências necessárias antes de começar.

## Decisões técnicas

- Repositórios isolam persistência e facilitam testes das regras.
- Pydantic mantém contratos HTTP explícitos e documentados pelo Swagger.
- Alembic versiona o schema; a aplicação não cria tabelas implicitamente.
- HTTPX centraliza timeout, erros de conexão e validação das respostas externas.
- O motor avalia a sequência persistida, sobrevivendo ao reinício do monitor.
- Um índice único parcial reforça no banco a regra de um incidente aberto por
  integração.
- Logs estruturados preservam contexto de troubleshooting sem usar `print()`.
- Variáveis específicas do Docker evitam que o Compose reutilize por engano a
  conexão local com Supabase.

## Limites atuais

- O monitor utiliza um único processo síncrono e intervalo fixo.
- O simulador mantém seus modos de falha em memória.
- As métricas usam todo o histórico, sem janela temporal configurável.
- Não há autenticação ou autorização porque todos os dados são fictícios e o
  objetivo atual é demonstrar operação e integração local.
