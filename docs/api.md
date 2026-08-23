# API de consulta

A Fase 7 expõe os dados operacionais do IntegrationOps por uma aplicação
FastAPI somente leitura, apoiada pelo PostgreSQL.

## Executar

Com `DATABASE_URL` configurada no `.env`:

```powershell
python -m uvicorn app.main:app --reload
```

Acesse a documentação interativa:

- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`
- OpenAPI JSON: `http://127.0.0.1:8000/openapi.json`

## Endpoints

| Método | Caminho | Descrição |
| --- | --- | --- |
| GET | `/health` | Verificar a disponibilidade da API e do PostgreSQL |
| GET | `/integrations` | Listar integrações monitoradas |
| GET | `/health-checks` | Listar o histórico de verificações |
| GET | `/incidents` | Listar incidentes operacionais |
| GET | `/incidents/{id}` | Consultar incidente e linha do tempo |
| GET | `/metrics` | Consultar métricas operacionais consolidadas |

Disponibilidade, MTTR, incidentes e latência estão detalhados em
[metrics.md](metrics.md).

## Paginação

Os endpoints de coleção aceitam `limit` de 1 a 100 e `offset` iniciado em zero.
A resposta contém a seguinte estrutura:

```text
items: lista de registros da página
total: quantidade total correspondente aos filtros
limit: tamanho máximo da página
offset: quantidade de registros ignorados
```

`total` representa todos os registros correspondentes aos filtros, não apenas
a página atual.

## Filtros

### Integrações

```text
/integrations?active=true
```

### Verificações de saúde

```text
/health-checks?integration=Inventory
/health-checks?status=FAILED
/health-checks?checked_from=2026-08-23T00:00:00Z
/health-checks?checked_to=2026-08-23T23:59:59Z
```

O filtro de integração ignora diferenças entre maiúsculas e minúsculas e aceita
nomes parciais. Os filtros de data usam ISO 8601. `checked_from` não pode ser
posterior a `checked_to`.

### Incidentes

```text
/incidents?status=OPEN
/incidents?severity=HIGH
/incidents?integration=Inventory
/incidents?status=RESOLVED&severity=HIGH
```

Os valores de enum suportados são publicados pelo Swagger.

## Respostas de erro

| HTTP | Significado |
| --- | --- |
| 404 | Incidente ou endpoint inexistente |
| 422 | Parâmetro de consulta inválido |
| 503 | PostgreSQL temporariamente indisponível |

Falhas do banco são registradas com o contexto da exceção, enquanto a resposta
HTTP evita expor credenciais ou detalhes internos da conexão.
