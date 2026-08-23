# Estratégia de testes

A suíte valida as regras de negócio sem depender de credenciais, rede externa ou
de uma instância ativa do Supabase. Isso mantém os resultados rápidos,
repetíveis e seguros para execução local e futura automação de CI.

## Organização

- `tests/unit`: verificador HTTP, motor de incidentes, repositório de resolução,
  fórmulas de métricas e transformações do dashboard.
- `tests/integration`: contratos das rotas FastAPI e execução real do script
  Streamlit por meio do framework de testes oficial.
- `tests/conftest.py`: snapshots e integrações fictícias compartilhadas.

Os testes de integração atuais são de componentes. A sessão de banco e as
respostas HTTP externas são substituídas por implementações determinísticas;
portanto, a suíte não altera dados do PostgreSQL ou do Supabase.

## Cenários cobertos

| Requisito | Cobertura |
| --- | --- |
| Monitoramento bem-sucedido | Resposta HTTP 200 com contrato válido |
| Timeout | Classificação como `TIMEOUT` |
| HTTP 500 | Classificação como `INTERNAL_SERVER_ERROR` |
| Três falhas consecutivas | Abertura de `INC-0001` com severidade alta |
| Não duplicação | Reutilização do incidente já aberto |
| Duas verificações bem-sucedidas | Resolução e evento auditável `RESOLVED` |
| Disponibilidade | Percentual geral e por integração |
| MTTR | Conversão da duração média de segundos para minutos |
| API | Saúde, métricas, erro 404 e validação de período |
| Dashboard | Renderização dos indicadores e falha tratada da API |

## Execução

Instale as dependências de desenvolvimento e execute toda a suíte:

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest
```

Para executar cada grupo separadamente:

```powershell
python -m pytest tests/unit
python -m pytest tests/integration
```

Nenhum dos comandos exige que FastAPI, Streamlit, simuladores ou PostgreSQL
estejam em execução.
