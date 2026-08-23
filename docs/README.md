# Documentação técnica

Este diretório reúne a documentação operacional e de engenharia do
IntegrationOps. O README principal apresenta o projeto; os documentos abaixo
aprofundam cada componente e seu modo de operação.

| Documento | Conteúdo |
| --- | --- |
| [architecture.md](architecture.md) | Arquitetura, fluxos, processos e decisões técnicas |
| [database.md](database.md) | Modelo relacional, índices, constraints e migrations |
| [simulator.md](simulator.md) | APIs fictícias e modos controlados de falha |
| [monitor.md](monitor.md) | Execução periódica, classificação de erros e logs |
| [incidents.md](incidents.md) | Abertura automática e regras de severidade |
| [recovery.md](recovery.md) | Recuperação e resolução automática |
| [api.md](api.md) | Endpoints, filtros, paginação e erros |
| [metrics.md](metrics.md) | Disponibilidade, MTTR, incidentes e latência |
| [dashboard.md](dashboard.md) | Painel Streamlit e regras de apresentação |
| [testing.md](testing.md) | Estratégia e execução dos testes automatizados |
| [docker.md](docker.md) | Containers, health checks e operação do Compose |
| [postman.md](postman.md) | Importação da collection e roteiro de demonstração |

## Caminhos recomendados

Para compreender a solução: arquitetura, banco, monitor, incidentes e API.

Para executar uma demonstração: Docker, Postman e dashboard.

Para investigar falhas: monitor, API, banco e testes.

Toda informação utilizada nos exemplos é fictícia. Credenciais e arquivos
`.env` locais não fazem parte da documentação nem do versionamento.
