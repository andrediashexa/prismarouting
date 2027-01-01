# show log: qué pasó en el equipo

Esta página muestra cómo leer el historial de eventos del equipo con `show log`. Úsela cuando quiera saber quién cambió qué, por qué algo se reinició o cuándo cayó un puerto o una sesión. Forma parte de [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX).


:::info
**En pocas palabras:** `show log` es un único registro, del equipo entero, escrito por quien actúa (la VTY, la API, el host). Sin opciones, muestra los últimos 50 eventos, el más nuevo al final. Filtre por tiempo (`since`, `last`), gravedad (`severity`), origen (`source`) y tipo (`kind`).

:::

# Qué es el registro

* Lo escribe quien actúa (la VTY, la API, el host), y nunca se copia del journal del sistema.
* Por eso las líneas de rutina que llenan el journal (`door: uid 1000: hostname -> 0` cada 2 s, el temporizador del `commit confirmed` que no tiene nada que hacer) no aparecen aquí.
* Está en `/var/log/prisma-routing/events.log`, en el volumen de registros. Sobrevive a reinicios y actualizaciones.
* Tiene tamaño limitado: dos archivos de 256 KiB, y el más antiguo sale.

# Ejemplos

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log since 2026-10-05
prisma> show log severity warning
prisma> show log source dataplane
prisma> show log since 1d source vty | match rollback
prisma> show log kind bgp
prisma> show log kind link since 1h
```

* `show log` trae los últimos 50.
* `last 20` trae los últimos 20; `since 2h`, todo lo de las últimas dos horas.
* `severity warning` muestra los avisos y lo que sea más grave.
* `source dataplane` muestra solo lo que vio el dataplane.
* `since 1d source vty | match rollback` encuentra los rollbacks hechos por la VTY en el último día.
* `kind bgp` y `kind link` muestran solo ese tipo de evento.

# Las opciones

| Opción | Valores | Qué hace |
|--------|---------|----------|
| `last <n>` | un número | Los últimos n eventos. Sin `last` ni `since`, los últimos 50 |
| `since <tiempo>` | `30m`, `1h`, `2d`, `1w` o una fecha ISO (`2026-10-05`, `2026-10-05T14:00`) | Los eventos desde entonces. Una fecha sin zona horaria usa la zona del equipo |
| `severity <nivel>` | `error`, `warning`, `notice` o `info` | Ese nivel y los más graves |
| `source <origen>` | `vty`, `api`, `host`, `dataplane` o `routing` | Quién vio el evento |
| `kind <tipo>` | vea la tabla de abajo | Qué es el evento |

`source` y `severity` eligen eventos completos.

## Los tipos (`kind`)

| Grupo | Tipos |
|-------|-------|
| Configuración y sistema | `commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`, `boot`, `upgraded` |
| Lo que el equipo ve pasar (desde la 0.152.0) | `link`, `transceiver`, `bgp`, `bfd`, `pool`, `collector`, `login`, `settings`, `gave-up` |
| Con PPPoE | `exit` (el plano de control PPPoE se detuvo, con el motivo), `radius` (un servidor RADIUS caído, y de vuelta), `trail` (la cabeza del registro de sesiones PPPoE, enviada fuera del equipo) |

Otras páginas citan también `show log kind dhcp`, `show log kind pppoe-client` y `show log kind flowspec`.

## Eventos largos

Un evento más ancho que la consola se dobla, con la continuación sangrada, como toda línea que imprime la VTY. La primera línea lleva la hora, el nivel, el origen y el comienzo de la frase, y es por ella que `| match` encuentra el evento.

# Guía de las páginas

| Página | Qué responde |
|--------|--------------|
| [show log: acciones y reinicios](/s/wiki-es/doc/show-log-acciones-y-reinicios-HxBTxbBNLk) | Commits, rollbacks, actualizaciones y reinicios, y cómo el equipo registra la causa de cada arranque |
| [show log: lo que el equipo ve pasar](/s/wiki-es/doc/show-log-lo-que-el-equipo-ve-pasar-O75vGh6IHK) | Enlaces, módulos, sesiones BGP y BFD, pools, colectores, logins y lo que ya estaba mal en el arranque |
| [show log: en vivo y en el syslog](/s/wiki-es/doc/show-log-en-vivo-y-en-el-syslog-zaA6cabba5) | Cómo seguirlo con `monitor log` y enviar el registro a un syslog |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
