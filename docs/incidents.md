# Motor de regras de incidente

A Fase 5 abre automaticamente um incidente quando uma integração atinge o
número configurado de verificações consecutivas com falha. O ciclo de
recuperação da Fase 6 está documentado em [recovery.md](recovery.md).

## Regra de abertura

```text
Verificação mais recente é FAILED
        |
        v
Contar verificações FAILED consecutivas
        |
        v
Contagem atingiu 3?
   |           |
   não         sim
   |           |
 encerrar      v
          Existe incidente OPEN?
             |          |
             sim        não
             |          |
          reutilizar    criar incidente + evento OPENED
```

O limite padrão é configurado por:

```env
INCIDENT_FAILURE_THRESHOLD=3
```

Uma verificação bem-sucedida interrompe a sequência de falhas.

## Regras de severidade

A severidade é centralizada em `monitor/incident_rules.py`. O motor escolhe o
maior impacto entre as verificações que originaram o incidente.

| Severidade | Condições |
| --- | --- |
| LOW | Alta latência |
| MEDIUM | HTTP 400, HTTP 404, JSON inválido ou payload inesperado |
| HIGH | HTTP 401, HTTP 500, HTTP 503, timeout ou falha de conexão |

Erros normalizados desconhecidos recebem `MEDIUM` por padrão.

## Conteúdo do incidente

Um incidente aberto automaticamente contém:

- código gerado por sequence, como `INC-0001`;
- referência da integração;
- título e descrição para troubleshooting;
- severidade calculada;
- status `OPEN`;
- timestamp UTC de abertura;
- um evento `OPENED` na linha do tempo.

A sequence `incident_code_seq` do PostgreSQL gera códigos com segurança entre
processos concorrentes. Um índice único parcial também impede mais de um
incidente `OPEN` para a mesma integração.

## Demonstração

Execute simulador e monitor em terminais separados. Ative a falha de Inventory:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/failure
```

Execute três ciclos do monitor:

```powershell
python -m monitor.integration_monitor --once
python -m monitor.integration_monitor --once
python -m monitor.integration_monitor --once
```

A terceira falha abre o incidente. Ciclos adicionais com falha reutilizam o
incidente aberto e não criam eventos duplicados.

## Validar no PostgreSQL

```sql
select
    inc.code,
    i.name as integration,
    inc.severity,
    inc.status,
    inc.opened_at,
    event.event_type,
    event.description
from incidents inc
join integrations i on i.id = inc.integration_id
join incident_events event on event.incident_id = inc.id
order by inc.opened_at desc;
```
