# IntegrationOps

Monitoramento de APIs e Gestão de Incidentes é um projeto de portfólio que simula o
monitoramento de integrações REST, a abertura automática de incidentes e o
acompanhamento de indicadores operacionais.

> Status: Fase 9 concluída — schema PostgreSQL, APIs simuladas, monitoramento,
> ciclo automático de incidentes, API de consulta, métricas operacionais e
> dashboard Streamlit.

## Objetivo da Fase 1

Estabelecer uma base Python executável, com configuração por ambiente e limites
claros entre API, persistência, monitoramento, simulação e apresentação. Nenhuma
regra de negócio foi antecipada nesta etapa.

## Arquitetura proposta

O projeto começa como um monólito modular. FastAPI, monitor e simuladores são
processos separáveis, mas reutilizam configuração, modelos, repositórios e
serviços. Essa abordagem mantém o desenvolvimento e a demonstração simples e
permite separar componentes futuramente sem duplicar o domínio.

```mermaid
flowchart LR
    S[APIs simuladas] --> M[Integration Monitor]
    M --> R[Incident Rule Engine]
    R --> DB[(PostgreSQL)]
    DB --> API[FastAPI]
    DB --> UI[Streamlit]
    API --> C[Clientes / Postman]
```

Responsabilidades principais:

- `app/api`: rotas HTTP e dependências do FastAPI.
- `app/core`: configuração, logging e recursos transversais.
- `app/database`: base declarativa, engine e ciclo de vida das sessões.
- `app/models`: entidades persistidas pelo SQLAlchemy.
- `migrations`: histórico versionado do schema gerenciado pelo Alembic.
- `app/repositories`: consultas e comandos de persistência.
- `app/schemas`: contratos Pydantic de entrada e saída.
- `app/services`: casos de uso e regras de aplicação compartilhadas.
- `monitor`: verificações periódicas e avaliação de incidentes.
- `simulator/mock_apis`: APIs fictícias de Order, Inventory e Billing.
- `dashboard`: interface operacional em Streamlit.
- `tests`: testes unitários e de integração.

## Estrutura inicial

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
├── monitor/
├── simulator/mock_apis/
├── dashboard/
├── tests/
│   ├── unit/
│   └── integration/
├── postman/
├── docs/
├── migrations/versions/
├── alembic.ini
├── .env.example
├── .gitignore
├── requirements.txt
├── requirements-dev.txt
└── README.md
```

## Tecnologias planejadas

Python 3.12+, FastAPI, PostgreSQL, SQLAlchemy 2, Alembic, Pydantic 2, HTTPX,
Streamlit, Pytest, Docker e Docker Compose.

## Executar no VS Code

### Pré-requisitos

- Python entre 3.12 e 3.14.
- Extensões **Python** e **Pylance** do VS Code.
- Git instalado. O Docker será necessário em uma fase posterior.

No Windows PowerShell, abra esta pasta no VS Code e execute:

```powershell
py -3.14 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
python -m uvicorn app.main:app --reload
```

Se outra versão compatível estiver instalada, substitua `-3.14` pela versão
disponível, por exemplo `-3.12`.

No VS Code, use `Ctrl+Shift+P`, selecione **Python: Select Interpreter** e
escolha `.venv\Scripts\python.exe`.

Acesse `http://127.0.0.1:8000/docs`. A página Swagger permite consultar a saúde
da aplicação, integrações, histórico de verificações e incidentes.

### APIs simuladas

Em outro terminal, execute:

```powershell
python -m uvicorn simulator.main:app --reload --port 8001
```

A documentação dos simuladores estará em
`http://127.0.0.1:8001/docs`. Consulte os modos de falha e o roteiro completo
em [docs/simulator.md](docs/simulator.md).

### Monitor de integrações

Com o simulador ativo, execute um ciclo:

```powershell
python -m monitor.integration_monitor --once
```

Para verificações periódicas:

```powershell
python -m monitor.integration_monitor
```

Configuração, classificação de falhas, logs e consultas de troubleshooting
estão em [docs/monitor.md](docs/monitor.md).

### Motor de regras de incidente

Após cada health check persistido, o motor avalia a sequência mais recente. Três
falhas consecutivas abrem um incidente e registram o evento `OPENED`; um
incidente já aberto impede duplicação.

Regras de severidade, concorrência e roteiro de demonstração estão em
[docs/incidents.md](docs/incidents.md).

### Recuperação automática

Um incidente aberto é resolvido após duas verificações consecutivas com
sucesso. A resolução preenche `resolved_at` e registra um evento `RESOLVED` na
mesma transação. Uma falha interrompe a sequência de recuperação.

Configuração e roteiro de validação estão em
[docs/recovery.md](docs/recovery.md).

### API de consulta

A API principal expõe `/health`, `/integrations`, `/health-checks`, `/incidents`
e `/incidents/{id}`. As coleções possuem paginação e filtros tipados, incluindo
status, severidade, integração e período de verificação.

Contratos, exemplos e respostas de erro estão em [docs/api.md](docs/api.md).

### Métricas operacionais

O endpoint `/metrics` calcula disponibilidade, MTTR, incidentes por status,
incidentes por integração e latência média, mínima e máxima. As consultas são
agregadas no PostgreSQL e retornam indicadores gerais e por integração.

Fórmulas, semântica de ausência de dados e estrutura da resposta estão em
[docs/metrics.md](docs/metrics.md).

### Dashboard operacional

Com a API principal ativa, execute em outro terminal:

```powershell
python -m streamlit run dashboard/app.py
```

O painel apresenta os quatro indicadores principais, status das integrações,
incidentes ativos, gráficos por integração e histórico recente. Configuração,
regras de status e tratamento de falhas estão em
[docs/dashboard.md](docs/dashboard.md).

## Configuração

Copie `.env.example` para `.env` e altere somente os valores locais. O arquivo
`.env` é ignorado pelo Git. As credenciais presentes no exemplo são fictícias e
destinadas apenas ao ambiente de desenvolvimento.

## Banco de dados

O schema inicial contém `integrations`, `health_checks`, `incidents` e
`incident_events`. Os relacionamentos, índices, constraints e decisões de
integridade estão detalhados em [docs/database.md](docs/database.md).

Com um PostgreSQL vazio disponível e `DATABASE_URL` configurada:

```powershell
python -m alembic upgrade head
python -m alembic current
```

Para apenas inspecionar o SQL PostgreSQL gerado, sem conexão:

```powershell
python -m alembic upgrade head --sql
```

## Validação rápida

Com o ambiente virtual ativo:

```powershell
python -c 'from app.main import app; print(app.title)'
python -m pytest
```

O primeiro comando deve exibir `IntegrationOps`. Enquanto ainda não houver
testes, o Pytest informará que nenhum teste foi coletado; a suíte será criada na
Fase 10.

## Roadmap

1. Arquitetura e estrutura inicial — concluída.
2. PostgreSQL e modelos — concluída.
3. APIs simuladas — concluída.
4. Monitor de integrações — concluída.
5. Motor de regras de incidente — concluída.
6. Recuperação automática — concluída.
7. API FastAPI — concluída.
8. Métricas — concluída.
9. Painel Streamlit — concluída.
10. Testes.
11. Docker.
12. Postman Collection.
13. Documentação final.
14. Demonstração para GitHub e LinkedIn.
