# show log: en vivo y en el syslog

Esta página muestra cómo seguir el registro de eventos en vivo y cómo enviarlo al syslog del NOC. Úsela durante un mantenimiento o para centralizar los eventos de los equipos.


:::info
**En pocas palabras:** `monitor log` muestra cada evento a medida que se escribe, hasta Ctrl-C, con los mismos filtros de `show log`. `system` > `logging` envía el registro a hasta cuatro colectores syslog. Esto **no** es la exportación de registros del CGNAT.

:::

# Seguir en vivo: `monitor log`

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind bgp last 5
```

* `monitor log` muestra el registro a medida que se escribe, una línea por evento, hasta Ctrl-C.
* `severity warning` sigue solo los avisos y lo que sea más grave.
* `kind bgp last 5` muestra los últimos 5 eventos de BGP y sigue mostrando los nuevos.

| Opción | Qué hace |
|--------|----------|
| `severity`, `source`, `kind` | Eligen lo que se sigue |
| `last`, `since` | Eligen lo que se muestra antes. Sin ninguno de los dos, empieza ahora |
| `seconds <n>` | Se detiene solo después de ese tiempo |

Un evento que llega después de su propia hora aparece cuando llega, con su hora. Ejemplos: el arranque del dataplane, que el host registra cuando lo ve; un login, con la hora del wtmp.

# Enviar a un syslog: `system` > `logging`

El registro va a hasta cuatro colectores syslog (RFC 5424, UDP o TCP), cada uno con su nivel mínimo.

* Quien envía es el propio vigilante, a partir del `events.log`, que sirve de cola.
* Un colector TCP que se cayó recibe lo que estaba esperando cuando vuelve, sin perder y sin repetir.
* `show system logging` muestra cada destino y si el vigilante está logrando entregar.

La configuración está en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3), y el paso a paso en [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb).


:::warning
**No es la exportación de registros del CGNAT** (`nat` > `cgnat` > `logging`), que es el registro de quién usó qué puerto público, para órdenes judiciales. Son dos configuraciones y dos flujos separados, y deben ir a colectores diferentes.

:::

# `show logging` es otra cosa

`show logging` sigue siendo el de FRR: la configuración de log de cada daemon de enrutamiento. No muestra lo que pasó; eso es `show log`.

# Ver también

* [show log: qué pasó en el equipo](/s/wiki-es/doc/show-log-que-paso-en-el-equipo-Q8eKCE3ces) — las opciones y los tipos de evento
