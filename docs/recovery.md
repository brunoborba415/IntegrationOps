# Recuperação automática de incidentes

A Fase 6 resolve um incidente aberto depois que a integração afetada produz
duas verificações consecutivas com sucesso.

## Regra de recuperação

```text
Existe incidente OPEN
        |
        v
Verificação mais recente é SUCCESS
        |
        v
Contar verificações SUCCESS consecutivas
        |
        v
Contagem atingiu 2?
   |           |
   não         sim
   |           |
manter OPEN    v
          definir RESOLVED
          preencher resolved_at
          adicionar evento RESOLVED
```

O limite padrão é configurável:

```env
INCIDENT_RECOVERY_THRESHOLD=2
```

Uma verificação com falha interrompe a sequência de recuperação. A linha da
integração é bloqueada durante a avaliação, impedindo que monitores concorrentes
abram ou resolvam incidentes simultaneamente para a mesma integração. A
atualização e seu evento são confirmados em uma única transação.

Nenhuma nova migration é necessária, pois `status`, `resolved_at` e o tipo de
evento `RESOLVED` fazem parte do schema inicial.

## Demonstração

Com um incidente de Inventory aberto, restaure o simulador:

```powershell
Invoke-RestMethod -Method Post http://127.0.0.1:8001/simulation/inventory/recovery
```

Execute um ciclo do monitor:

```powershell
python -m monitor.integration_monitor --once
```

O incidente permanece `OPEN`, e o log estruturado informa o progresso como
`consecutive_successes=1` e `recovery_threshold=2`.

Execute o segundo ciclo:

```powershell
python -m monitor.integration_monitor --once
```

O incidente passa para `RESOLVED`, `resolved_at` é preenchido e um evento
`RESOLVED` é adicionado. Novos ciclos bem-sucedidos não duplicam eventos.

## Validar no PostgreSQL

```sql
select
    inc.code,
    i.name as integration,
    inc.status,
    inc.opened_at,
    inc.resolved_at,
    event.event_type,
    event.description,
    event.created_at
from incidents inc
join integrations i on i.id = inc.integration_id
join incident_events event on event.incident_id = inc.id
order by inc.opened_at desc, event.created_at;
```
