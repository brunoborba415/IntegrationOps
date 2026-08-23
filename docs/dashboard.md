# Dashboard operacional

A Fase 9 apresenta os dados do IntegrationOps em um painel Streamlit simples,
corporativo e orientado à operação. O dashboard consome somente a API FastAPI;
ele não acessa o PostgreSQL diretamente.

## Pré-requisitos

- Dependências instaladas com `requirements.txt`;
- `DASHBOARD_API_URL` configurada no `.env`;
- API principal em execução.

O valor padrão para desenvolvimento é:

```env
DASHBOARD_API_URL=http://127.0.0.1:8000
```

## Executar

No primeiro terminal, inicie a API:

```powershell
python -m uvicorn app.main:app --reload
```

No segundo terminal, inicie o dashboard:

```powershell
python -m streamlit run dashboard/app.py
```

Acesse:

```text
http://127.0.0.1:8501
```

## Conteúdo do painel

### Indicadores principais

- Disponibilidade do sistema;
- Incidentes abertos;
- MTTR;
- Tempo médio de resposta.

### Status das integrações

A tabela utiliza a verificação mais recente disponível:

- `Saudável`: último resultado `SUCCESS` e nenhum incidente aberto;
- `Em recuperação`: último resultado `SUCCESS`, mas incidente ainda aberto;
- `Falha`: último resultado `FAILED`;
- `Sem dados`: nenhuma verificação encontrada.

### Incidentes ativos

Apresenta código, integração, severidade, abertura em UTC e duração. Quando não
há incidentes `OPEN`, o painel exibe um estado vazio informativo.

### Gráficos

- Quantidade total de incidentes por integração;
- Percentual de disponibilidade por integração.

### Histórico recente

Mostra as vinte verificações mais recentes, incluindo status HTTP, latência,
resultado e mensagem de erro para troubleshooting.

## Atualização e cache

As respostas da API permanecem em cache por 15 segundos. O botão
`Atualizar agora` limpa esse cache e solicita os dados novamente.

O dashboard consulta:

```text
GET /metrics
GET /integrations?active=true
GET /health-checks
GET /incidents?status=OPEN
```

Timeout, falha de conexão, erro HTTP, JSON inválido e contrato inesperado são
tratados com mensagens legíveis. Credenciais ou detalhes internos da conexão
com o banco não são exibidos.

## Aparência

O tema utiliza azul acinzentado, branco e tons neutros. Cores foram limitadas
a elementos de hierarquia e gráficos, priorizando leitura e aparência
corporativa.

