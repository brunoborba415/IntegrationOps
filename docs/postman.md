# Collection Postman

A collection Postman v2.1 contém variáveis, descrições e testes pós-resposta.
Nenhuma credencial ou informação real está incluída.

## Arquivos

- `postman/IntegrationOps.postman_collection.json`: collection principal.
- `postman/IntegrationOps.local.postman_environment.json`: URLs e valores para
  execução local.

## Importar

1. Inicie o IntegrationOps localmente ou com `docker compose up --build`.
2. No Postman, selecione **Import**.
3. Importe os dois arquivos da pasta `postman`.
4. Selecione o ambiente **IntegrationOps — Local**.
5. Execute primeiro a pasta **01 — Saúde dos serviços**.

## Variáveis

| Variável | Valor local | Finalidade |
| --- | --- | --- |
| `base_url` | `http://localhost:8000` | API FastAPI principal |
| `simulator_url` | `http://localhost:8001` | APIs e controles simulados |
| `integration_name` | `Inventory` | Filtro parcial das consultas |
| `incident_id` | `1` | Incidente usado na consulta detalhada |

A requisição **Listar incidentes abertos** atualiza automaticamente
`incident_id` quando encontra um registro.

## Pastas da collection

- **01 — Saúde dos serviços**: API, banco e simulador.
- **02 — Consultas operacionais**: integrações, health checks e métricas.
- **03 — Incidentes**: abertos, alta severidade, resolvidos e detalhes.
- **04 — Simulação de falhas**: estado, funcionamento normal, falha,
  recuperação, alta latência e reset.

Cada requisição possui testes simples de status e contrato que aparecem na aba
**Test Results** do Postman.

## Roteiro de demonstração

Para uma demonstração rápida, configure antes de iniciar os serviços:

```dotenv
MONITOR_INTERVAL_SECONDS=5
```

Depois execute as requisições nesta ordem:

1. **Restaurar todas as simulações**.
2. **Inventory API — funcionamento normal**.
3. **Ativar falha — Inventory API**.
4. Aguarde três ciclos do monitor.
5. **Histórico — Inventory API**.
6. **Listar incidentes abertos**.
7. **Consultar incidente detalhado**.
8. **Ativar recuperação — Inventory API**.
9. Aguarde dois ciclos do monitor.
10. **Listar incidentes resolvidos**.
11. **Métricas operacionais**.

Para acompanhar a automação com Docker:

```powershell
docker compose logs -f monitor
```

Não execute toda a pasta de simulação de uma só vez durante a apresentação: a
requisição de recuperação seria enviada imediatamente depois da falha, antes de
o monitor completar os três ciclos necessários.

## Execução sem Docker

Com backend, simulador e monitor iniciados nos terminais do VS Code, mantenha os
valores padrão do ambiente local. O comportamento das requisições é o mesmo.
