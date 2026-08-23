# Modelo de banco de dados

O IntegrationOps utiliza PostgreSQL por meio do SQLAlchemy 2. As alterações do
schema são versionadas com Alembic; a inicialização da aplicação não cria
tabelas implicitamente.

## Diagrama de entidades e relacionamentos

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

## Decisões de projeto

- Os IDs usam colunas identity do PostgreSQL e os timestamps incluem fuso
  horário.
- As integrações são desativadas pelo campo `active`; as chaves estrangeiras
  restringem a exclusão definitiva para preservar o histórico operacional.
- Os eventos são registros subordinados de auditoria e usam exclusão em
  cascata somente quando o incidente pai é removido explicitamente.
- `payload_summary` utiliza JSONB e contém apenas contexto sanitizado para
  troubleshooting, nunca credenciais ou payloads sensíveis completos.
- Um índice único parcial permite somente um incidente `OPEN` por integração.
- Uma sequence do PostgreSQL gera códigos de incidente legíveis e seguros em
  cenários concorrentes.
- Índices compostos atendem aos filtros e consultas cronológicas planejados.

## Aplicar migrations

Configure `DATABASE_URL` no `.env` local, crie o banco PostgreSQL vazio e
execute:

```powershell
python -m alembic upgrade head
python -m alembic current
```

Para gerar o SQL sem conectar ao PostgreSQL:

```powershell
python -m alembic upgrade head --sql
```

Para reverter o schema inicial:

```powershell
python -m alembic downgrade base
```
