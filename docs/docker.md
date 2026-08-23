# Execução com Docker

Todos os processos do IntegrationOps utilizam uma imagem Python reutilizável e
são conectados pela rede interna criada pelo Docker Compose.

## Serviços

| Serviço | Responsabilidade | Porta local |
| --- | --- | --- |
| `postgres` | Banco PostgreSQL e volume persistente | `5432` |
| `backend` | API FastAPI e execução das migrations | `8000` |
| `simulator` | APIs fictícias e controles de falha | `8001` |
| `monitor` | Verificações periódicas e regras de incidente | nenhuma |
| `dashboard` | Painel Streamlit | `8501` |

O backend aguarda o health check do PostgreSQL e aplica `alembic upgrade head`
antes de iniciar. O monitor só começa após backend e simulador ficarem saudáveis.

## Iniciar

É necessário instalar e iniciar o Docker Desktop. Na raiz do repositório:

```powershell
docker compose up --build
```

Para executar em segundo plano:

```powershell
docker compose up --build -d
docker compose ps
```

Depois da inicialização:

- API principal: `http://localhost:8000/docs`
- APIs simuladas: `http://localhost:8001/docs`
- Dashboard: `http://localhost:8501`

## Logs e diagnóstico

```powershell
docker compose logs -f backend
docker compose logs -f monitor
docker compose exec backend python -m alembic current
```

Os health checks também podem ser observados com `docker compose ps`. Se um
serviço não iniciar, examine primeiro o log desse serviço e depois as condições
dos serviços dos quais ele depende.

## Parar e limpar

Para parar os containers preservando os dados:

```powershell
docker compose down
```

O comando abaixo também remove o volume PostgreSQL e apaga definitivamente os
dados locais do projeto:

```powershell
docker compose down --volumes
```

## Variáveis e Supabase

O Compose usa `DOCKER_DATABASE_URL`, cujo hostname é `postgres`, e não reutiliza
o `DATABASE_URL` configurado para execução local ou Supabase. Isso evita que uma
demonstração Docker altere acidentalmente o banco remoto.

Os valores `POSTGRES_DB`, `POSTGRES_USER` e `POSTGRES_PASSWORD` precisam ser
compatíveis com `DOCKER_DATABASE_URL`. Para a demonstração local, os padrões do
`.env.example` já são consistentes e não representam credenciais reais.

Se a porta 5432 já estiver ocupada, altere somente a porta publicada:

```dotenv
POSTGRES_PORT=5433
```

Os containers continuam usando `postgres:5432` dentro da rede interna.

## Fluxo de demonstração

Com todos os serviços ativos, provoque uma falha:

```powershell
Invoke-RestMethod -Method Post http://localhost:8001/simulation/inventory/failure
docker compose logs -f monitor
```

Após três ciclos, consulte o incidente no dashboard ou em `/incidents`. Em
seguida, restaure a integração:

```powershell
Invoke-RestMethod -Method Post http://localhost:8001/simulation/inventory/recovery
```

Após dois ciclos bem-sucedidos, o incidente deve aparecer como resolvido.
