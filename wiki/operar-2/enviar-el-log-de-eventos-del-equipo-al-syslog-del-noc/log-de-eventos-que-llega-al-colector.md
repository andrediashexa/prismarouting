# Log de eventos: qué llega al colector

Esta página muestra el formato exacto de cada evento en el syslog, para que usted arme los filtros del colector. También muestra por dónde más salen los mismos eventos.

# El formato del mensaje

Cada evento se convierte en un mensaje RFC 5424:

| Parte del mensaje | Qué va en ella |
|-------------------|----------------|
| facility          | `daemon`       |
| severidad syslog  | el nivel del evento: `error` 3, `warning` 4, `notice` 5, `info` 6 |
| HOSTNAME          | el nombre del equipo |
| APP-NAME          | `prisma-routing` |
| MSGID             | el tipo del evento en mayúsculas (`LINK`, `BGP`, `LOGIN`, `COMMIT`...) |
| datos estructurados | los campos del evento, bajo el número de empresa del producto, `event@67033` |
| hora              | en UTC         |

Un commit hecho desde la VTY y un login con contraseña incorrecta, en un equipo llamado `edge-1`, llegan así (un mensaje por línea):

```
<29>1 2026-10-07T14:02:11.250Z edge-1 prisma-routing - COMMIT [event@67033 source="vty" kind="commit" account="ana" origin="ssh 192.0.2.50"] configuration committed: NOC syslog (by ana, from ssh 192.0.2.50)
<28>1 2026-10-07T14:02:51.250Z edge-1 prisma-routing - LOGIN [event@67033 source="host" kind="login" subject="noc" reason="authentication failed" origin="ssh 203.0.113.9"] failed login as noc (from ssh 203.0.113.9)
```

Los parámetros posibles son `source`, `kind`, `subject` (la interfaz, el vecino, el pool, la cuenta), `reason`, `account`, `origin`, `cause` y `component`. Un parámetro vacío no se envía.

Filtrar en el colector por MSGID o por el parámetro `kind` da lo mismo que `show log kind` en el equipo.

# Otras salidas de los mismos eventos

| Salida | Qué sale por ella |
|--------|-------------------|
| API de gestión (`ListEvents` y el flujo `WatchEvents`) | todos los eventos |
| Notificaciones SNMP | solo los que tienen un objeto en la MIB: enlace, sesión BGP y BFD, pool sin bloques, módulo |
| Syslog (esta página) | todos; los logins, commits y reinicios **solo** salen por aquí o por la API, nunca por SNMP |

Vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z).

# Ver también

* [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb)
