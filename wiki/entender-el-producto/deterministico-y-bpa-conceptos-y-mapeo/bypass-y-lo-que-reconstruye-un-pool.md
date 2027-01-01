# Bypass y lo que reconstruye un pool

Esta página dice qué tráfico sale sin traducción y qué cambios de configuración tumban un pool. Léala antes de modificar un pool que ya tiene tráfico.


:::info
**En pocas palabras:** `bypass` hace que un prefijo salga sin traducción y **sin gastar puerto**. Cambiar el **mapeo** reconstruye el pool (y tumba las sesiones); cambiar el resto se aplica con el pool pasando tráfico.

:::

# Tráfico que no se traduce

El `bypass` hace que un prefijo salga sin traducción y, lo que importa tanto como eso, **sin asignar nada**.

La segunda mitad es la que suele faltar en otros equipos. Un bypass aplicado *después* de la asignación sale sin traducción, pero ya consumió un puerto del bloque de un suscriptor que nunca lo necesitó. Aquí las dos propiedades (no traducir y no asignar) se verifican sobre el paquete.

El tráfico de un suscriptor destinado **al propio equipo** (el gateway, la dirección del uplink, su SSH o su DNS) también pasa sin traducción y sin sesión.

# Qué cambia sin reconstruir el pool

La regla: **cambia el mapeo → reconstruye; no cambia → se aplica en el lugar.** Reconstruir tumba las sesiones del pool.

| Reconstruye el pool (es mapeo) | Se aplica en un pool con tráfico |
|--------------------------------|----------------------------------|
| Prefijo: `prefix-inside` y `prefix-outside`, o lo que resuelven las listas de `prefix-list-inside` y `prefix-list-outside` | Timeouts                         |
| `block-size`, `ports`          | ALGs                             |
| `policy`, `mode`               | Límites                          |
| `vrf`, `outside-vrf`           | MSS                              |
| `reserve`                      | Bypass, reenvíos de puertos      |
| En un pool NAT64: `subscriber-length` y `nat64-prefix` | `max-blocks`, `initial-allocation` |

Cambiar una prefix-list que usa un pool reconstruye ese pool, igual que cambiar el prefijo escrito.

Esto no es optimización, es corrección. Tumbar toda la base de suscriptores para desactivar un ALG, limitar una máquina infectada o darle un puerto de entrada a un cliente no es un cambio que alguien pediría.

# Ver también

* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) — la visión general
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — donde la teoría se vuelve un campo configurable
