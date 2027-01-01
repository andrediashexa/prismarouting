# Pool: timeouts y límites por suscriptor

Esta página reúne los ajustes que controlan cuánto dura una sesión y cuánto del pool puede usar cada suscriptor. Todos se aplican **en caliente**: cambiarlos no corta a nadie.


:::info
**En pocas palabras:** los timeouts del pool sobrescriben los globales; los límites (`max-sessions`, `max-session-rate`) protegen el pool de una máquina infectada; el `utilisation-alarm` avisa antes de que se agote el bloque de un suscriptor.

:::

# Ejemplo

```
prisma# [edit nat / cgnat / pool residencial] timeout udp 300
prisma# [edit nat / cgnat / pool residencial] max-sessions 2000
prisma# [edit nat / cgnat / pool residencial] max-session-rate 200
prisma# [edit nat / cgnat / pool residencial] utilisation-alarm 85
```


1. `timeout udp 300`: una sesión UDP inactiva hace 300 segundos sale de la tabla, en este pool.
2. `max-sessions 2000`: cada suscriptor puede tener hasta 2000 sesiones al mismo tiempo.
3. `max-session-rate 200`: cada suscriptor puede abrir hasta 200 sesiones nuevas por segundo.
4. `utilisation-alarm 85`: el equipo registra en el log una vez cuando el bloque de un suscriptor llega al 85% de uso.

# Timeouts del pool

`timeout <tipo> <segundos>`, de `1` a `4294967295`. Si falta, el pool hereda el global (en `nat` > `cgnat`).

Cero no es un timeout: es el valor que el equipo lee como "no toque este". Por eso se rechaza en el momento en que usted lo escribe, y no se ignora en silencio.

| Tipo | Qué expira |
|------|------------|
| `udp` | sesiones UDP |
| `icmp` | sesiones ICMP |
| `tcp-syn` | TCP semiabierto |
| `tcp-transitory` | TCP en transición |
| `tcp-established` | TCP establecido |
| `gre` | el mapeo GRE de una llamada PPTP |
| `port-holddown` | cuánto tiempo espera un puerto liberado antes de reutilizarse |
| `alg-expect` | cuánto tiempo espera un puerto de medios anunciado |

`port-holddown` no es un detalle: reutilizar un puerto de inmediato hace que el registro de quien lo usaba se superponga con el del próximo dueño.

# Límites por suscriptor

| Comando | Argumento | Qué limita |
|---------|-----------|------------|
| `max-blocks <n>` | `<1-255>` | cuántos bloques puede retener un suscriptor |
| `initial-allocation <puertos>` | un número entero de bloques | cuántos puertos recibe de una vez un suscriptor nuevo de un pool dinámico |
| `block-stride <n>` | `<0-65535>` | distancia entre los bloques de un mismo suscriptor; `0` deja que el pool elija |
| `max-sessions <n>` | `<0-4294967295>` | máximo de sesiones simultáneas por suscriptor; `0` = ilimitado |
| `max-session-rate <n>` | `<0-4294967295>` | máximo de sesiones nuevas por segundo, por suscriptor; `0` = ilimitado |
| `utilisation-alarm <pct>` | `<1-100>` | registra en el log una vez cuando el bloque de un suscriptor alcanza ese porcentaje |

* `max-sessions` y `max-session-rate` son la defensa contra una máquina infectada que consume el pool entero.
* `utilisation-alarm` avisa **antes** del agotamiento, no después.
* `max-blocks`, `initial-allocation` y `block-stride` se explican con ejemplos en [Pool: prefix-list, rango de puertos y reserva](/s/wiki-es/doc/pool-prefix-list-rango-de-puertos-y-reserva-T7rbw88II7).

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la visión general
* [Pool: bypass, reenvío de puertos, filtro, MSS y ALGs](/s/wiki-es/doc/pool-bypass-reenvio-de-puertos-filtro-mss-y-algs-ADOPO1nWsu) — la página siguiente
