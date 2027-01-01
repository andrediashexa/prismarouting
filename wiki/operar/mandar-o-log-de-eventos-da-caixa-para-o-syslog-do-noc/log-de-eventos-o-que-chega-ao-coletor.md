# Log de eventos: o que chega ao coletor

Esta página mostra o formato exato de cada evento no syslog, para você montar os filtros do coletor. Mostra também por onde mais os mesmos eventos saem.

# O formato da mensagem

Cada evento vira uma mensagem RFC 5424:

| Parte da mensagem | O que vai nela |
|-------------------|----------------|
| facility          | `daemon`       |
| severidade syslog | o nível do evento: `error` 3, `warning` 4, `notice` 5, `info` 6 |
| HOSTNAME          | o nome da caixa |
| APP-NAME          | `prisma-routing` |
| MSGID             | o tipo do evento em maiúsculas (`LINK`, `BGP`, `LOGIN`, `COMMIT`...) |
| dados estruturados | os campos do evento, sob o número de empresa do produto, `event@67033` |
| hora              | em UTC         |

Um commit feito pela VTY e um login com senha errada, numa caixa chamada `edge-1`, chegam assim (uma mensagem por linha):

```
<29>1 2026-10-07T14:02:11.250Z edge-1 prisma-routing - COMMIT [event@67033 source="vty" kind="commit" account="ana" origin="ssh 192.0.2.50"] configuration committed: NOC syslog (by ana, from ssh 192.0.2.50)
<28>1 2026-10-07T14:02:51.250Z edge-1 prisma-routing - LOGIN [event@67033 source="host" kind="login" subject="noc" reason="authentication failed" origin="ssh 203.0.113.9"] failed login as noc (from ssh 203.0.113.9)
```

Os parâmetros possíveis são `source`, `kind`, `subject` (a interface, o vizinho, o pool, a conta), `reason`, `account`, `origin`, `cause` e `component`. Um parâmetro vazio não vai.

Filtrar no coletor por MSGID ou pelo parâmetro `kind` dá o mesmo que `show log kind` na caixa.

# Outras saídas dos mesmos eventos

| Saída | O que sai por ela |
|-------|-------------------|
| API de gerência (`ListEvents` e o fluxo `WatchEvents`) | todos os eventos  |
| Notificações SNMP | só os que têm um objeto na MIB: enlace, sessão BGP e BFD, pool sem bloco, módulo |
| Syslog (esta página) | todos; logins, commits e reinícios **só** saem por aqui ou pela API, nunca por SNMP |

Veja [Monitoramento e SNMP](/s/wiki/doc/monitoramento-e-snmp-YGn85RpUAb).

# Ver também

* [Mandar o log de eventos da caixa para o syslog do NOC](/s/wiki/doc/mandar-o-log-de-eventos-da-caixa-para-o-syslog-do-noc-N2uzxgzpZX)
