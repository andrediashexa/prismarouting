# Enviar el registro de eventos a un syslog

Esta página muestra los comandos de `system` > `logging`, que envían el registro de eventos del equipo a hasta cuatro colectores syslog. La tarea completa, con cómo verificar, está en [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb).


:::info
**En pocas palabras:** `host <dirección>` dentro de `system` > `logging` envía los eventos (commits, reinicios, enlaces, BGP, BFD, logins...) a un syslog. Vale en el `commit`. Por TCP, no se pierde nada si el colector se cae. Esto **no** es la exportación del CGNAT.

:::

# Ejemplo

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```


1. `host 192.0.2.10` envía todo, por UDP, al puerto 514.
2. `host 192.0.2.11 protocol tcp severity warning` envía, por TCP, solo los eventos de nivel `warning` o más graves.

Lo que se envía es lo mismo que muestra el `show log`: commits, reinicios con la causa, enlaces, módulos, sesiones BGP y BFD, pools sin bloques, logins.

# Las opciones de `host`

| Opción | Por defecto | Qué hace |
|--------|-------------|----------|
| `port <n>` | 514 en UDP, 601 en TCP | el puerto del colector |
| `protocol udp\|tcp` | `udp`       | UDP: un datagrama por evento. TCP: un flujo, con el entramado por conteo de octetos (RFC 6587) |
| `severity error\|warning\|notice\|info` | `info` (todo) | el nivel mínimo enviado: ese y los más graves |
| `source-address <dirección>` | la de la ruta | la dirección de origen |
| `vrf <nombre>` | la tabla por defecto | la VRF por donde sale; tiene que ser un `vrf <nombre> table <n>` de la configuración |

* `no host <dirección>` deja de enviarle.
* Un segundo `host` con la misma dirección sustituye al primero.
* El colector es una **dirección**, nunca un nombre: un equipo cuyo DNS se cayó es justamente el que más necesita enviar los eventos.
* Vale en el `commit`, sin reiniciar nada.

# El formato

Cada evento sale en RFC 5424, facility `daemon`, con el tipo de evento (`LINK`, `BGP`, `COMMIT`...) en el MSGID y los campos como datos estructurados:

```
<28>1 2026-10-07T00:01:01.250Z edge-1 prisma-routing - LINK [event@67033
source="dataplane" kind="link" subject="memif1/0" reason="link"] interface
memif1/0: link down, administratively up: the wire or the far end
```

# No se pierde nada si el colector TCP se cae

Quien envía es el vigía de eventos del equipo, a partir del propio `events.log`, que sirve de cola. Cada destino guarda hasta dónde ya envió, y lo que quedó esperando se envía cuando el colector vuelve — sin repetir —, incluso después de reiniciar el vigía o el equipo.


:::warning
**No lo confunda con la exportación del CGNAT.** `nat` > `cgnat` > `logging syslog` envía los registros de quién usó qué puerto público, para órdenes judiciales, y sigue igual. Son dos configuraciones y dos flujos separados — uno no lleva las líneas del otro — y deben ir a colectores diferentes.

:::

# Cómo saber si salió bien

`show system logging` dice cada destino y si está llegando:

```
192.0.2.10:514 udp  info and above
  sending
  sent 3 event(s) since the watcher started, the last at 2026-10-07 00:01:01
192.0.2.11:601 tcp  warning and above
  not reached: connection refused; tried again every 30 s
  sent 0 event(s) since the watcher started
```

# Próximo paso

* [La gestión en una VRF propia](/s/wiki-es/doc/la-gestion-en-una-vrf-propia-f40NstAK2j)
