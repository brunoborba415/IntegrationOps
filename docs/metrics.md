# Métricas operacionais

O serviço calcula indicadores sobre todo o histórico persistido e os expõe em:

```text
GET /metrics
```

As agregações são executadas diretamente no PostgreSQL. O service converte
durações, calcula percentuais e arredonda valores para duas casas decimais.

## Estrutura da resposta

```text
generated_at
scope: all_time
system
  total_health_checks
  successful_health_checks
  availability_percentage
  average_response_time_ms
  mttr_minutes
  incidents
    total
    open
    resolved
integrations
  integration_id
  integration_name
  active
  total_health_checks
  successful_health_checks
  availability_percentage
  latency
    average_ms
    minimum_ms
    maximum_ms
  incidents
    total
    open
    resolved
```

## Disponibilidade

```text
verificações SUCCESS / total de verificações * 100
```

O cálculo é apresentado para o sistema e para cada integração. Quando não há
verificações, o valor é `null`, pois ainda não existe amostra para calcular o
percentual.

## MTTR

O Mean Time To Repair considera somente incidentes `RESOLVED` com
`resolved_at` preenchido:

```text
média de (resolved_at - opened_at), em minutos
```

Quando ainda não existe incidente resolvido, `mttr_minutes` retorna `null`.

## Incidentes

As contagens gerais e por integração são separadas em:

- `total`;
- `open`;
- `resolved`.

Os nomes dos campos JSON seguem em inglês para manter o contrato técnico
estável; os valores persistidos continuam sendo `OPEN` e `RESOLVED`.

## Latência

Cada integração apresenta média, mínimo e máximo em milissegundos. O indicador
considera todas as verificações persistidas, inclusive falhas, pois o tempo
gasto até um erro ou timeout também representa experiência operacional.

## Consultar

Com a API principal ativa:

```powershell
Invoke-RestMethod http://127.0.0.1:8000/metrics
```

O contrato completo também está disponível no Swagger:

```text
http://127.0.0.1:8000/docs
```

Esta primeira versão utiliza o escopo `all_time`. Filtros temporais podem ser
adicionados posteriormente sem alterar a estrutura principal da resposta.
