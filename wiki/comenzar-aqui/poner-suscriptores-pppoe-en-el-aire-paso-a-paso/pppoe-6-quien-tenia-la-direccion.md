# PPPoE 6: quién tenía la dirección

Último paso de la guía PPPoE: descubrir qué suscriptor usaba una dirección (y un puerto) en un instante dado.

# 10. Consulte el historial de sesiones

Con PPPoE, la dirección interna se entrega al marcar, por orden de llegada. La respuesta viene en dos etapas:


1. El CGNAT dice qué dirección interna estaba detrás de una IP pública y de un puerto.
2. El **historial de sesiones** del equipo dice quién tenía esa dirección interna en ese instante. Se graba al inicio y al final de cada sesión, responda o no el RADIUS.

```
prisma> show pppoe history address 100.64.0.10 at 2026-10-13T02:51:00Z
prisma> show pppoe history user <nome>
prisma> show pppoe history verify
```

El `verify` revisa la cadena de hashes del historial (cada registro lleva el hash del anterior, así que una alteración en el medio se nota). Cuando la cadena cuadra, dice `chain intact` y la cabeza de la cadena.

En un pool determinístico, las dos etapas salen de una sola vez:

```
prisma> show cgnat translation 203.0.113.5 1029 at 2026-10-13T02:51:00Z
```


:::warning
**Sin un colector de syslog, la prueba del historial queda solo dentro del equipo.** El equipo envía la cabeza de la cadena hacia fuera como evento `trail`, pero solo sale si hay un colector configurado en `system` > `logging`. Configúrelo antes de poner suscriptores reales, junto con el colector IPFIX si el pool es dinámico. Vea [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy).

:::

# Cómo saber si salió bien

`show pppoe history verify` dice `chain intact`. Después, revise la lista completa en [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB).
