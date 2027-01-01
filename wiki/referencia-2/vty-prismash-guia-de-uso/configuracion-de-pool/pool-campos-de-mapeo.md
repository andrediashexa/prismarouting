# Pool: campos de mapeo

Esta página lista los campos que definen el **mapeo** de un pool: quiénes son los suscriptores, por qué direcciones públicas salen y en qué bloques de puertos. Cambiar cualquiera de ellos reconstruye el pool.


:::warning
**Todos los campos de esta página cortan las sesiones del pool cuando cambian**, y el cambio exige `commit remap`. Vea la división en [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).

:::

# Ejemplo

```
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] prefix-outside 203.0.113.0/28
prisma# [edit nat / cgnat / pool residencial] block-size 512
prisma# [edit nat / cgnat / pool residencial] policy interleaved
prisma# [edit nat / cgnat / pool residencial] mode deterministic
```

Los suscriptores de `100.64.0.0/22` salen por las direcciones de `203.0.113.0/28`, en bloques de 512 puertos, con los vecinos repartidos por direcciones públicas diferentes, y el bloque de cada uno calculado con la fórmula.

# Prefijos: quién entra y por dónde sale

| Comando | Argumento | Qué define |
|---------|-----------|------------|
| `prefix-inside <prefijo>` | `<A.B.C.D/M\|X:X::X:X/M>` | prefijo interno (los suscriptores); se puede repetir. IPv6 hace del pool un pool NAT64 ([Pool NAT64](/s/wiki-es/doc/pool-nat64-suscriptores-solo-ipv6-r5b3kEqjN4)) |
| `prefix-outside <prefijo>` | `<A.B.C.D/M>` | prefijo público; se puede repetir |
| `subscriber-length <n>` | `<32-128>` | solo NAT64: el tamaño del prefijo IPv6 de **un** suscriptor — el prefijo delegado, por ejemplo `56` |
| `nat64-prefix <prefijo>` | `<X:X::X:X/M>` | solo NAT64: dónde están los destinos IPv4 (RFC 6052); si falta, vale `64:ff9b::/96` |

* Los dos lados son obligatorios. El `commit` rechaza un pool sin `prefix-inside` o sin `prefix-outside` (o sin la `prefix-list-inside`/`prefix-list-outside` de ese lado, en [Pool: prefix-list, rango de puertos y reserva](/s/wiki-es/doc/pool-prefix-list-rango-de-puertos-y-reserva-T7rbw88II7)).
* `prefix-outside` y `bypass` son IPv4. `prefix-inside` es IPv4 o, en un pool NAT64, IPv6 — nunca los dos en el mismo pool.
* Un prefijo con bits de host (`100.64.0.1/10`) se rechaza diciendo qué red nombra (`100.64.0.0/10`).
* Un `/0` se rechaza: toda dirección no es pool ni bypass.

Hasta la 0.148.2, `prefix-inside` y `prefix-outside` se llamaban `inside` y `outside`. Los nombres antiguos se siguen leyendo — de una configuración guardada, de una revisión de rollback o escritos a mano —, pero el equipo solo escribe los nuevos, y el `?` solo ofrece los nuevos. El papel de una interfaz en el CGNAT (`interface <nombre> inside|outside`) no cambió.

# Bloques y puertos

| Comando | Argumento | Qué define |
|---------|-----------|------------|
| `block-size <n>` | `<64-32768>` | puertos por bloque, potencia de dos; por defecto `512`. Un número que no es potencia de dos se rechaza con las dos potencias más cercanas |
| `ports <min> <max>` | `<1-65535> <1-65535>` | rango de puertos utilizable; si falta, vale el rango del propio equipo |
| `reserve <n>` | `<0-65535>` | bloques de **cada** dirección pública guardados fuera de la fórmula, para darle a quien llene el suyo; `0` = ninguno. Solo en `mode deterministic` |

Las verificaciones de `ports` y la reserva se explican en [Pool: prefix-list, rango de puertos y reserva](/s/wiki-es/doc/pool-prefix-list-rango-de-puertos-y-reserva-T7rbw88II7).

# Política: vecinos juntos o repartidos

| Comando | Qué define |
|---------|------------|
| `policy interleaved` | vecinos en direcciones públicas distintas; es el valor por defecto |
| `policy blocked` | vecinos en la misma dirección pública |

`interleaved` reparte a los vecinos por direcciones públicas distintas. Eso diluye el impacto de un bloqueo de reputación en una IP: si un sitio bloquea una dirección, caen menos vecinos juntos.

# Modo: determinístico o BPA

| Comando | Qué define |
|---------|------------|
| `mode deterministic` | por fórmula, sin log de asignación: al suscriptor se lo encuentra por la configuración en vigor. Es el valor por defecto. Solo se registra el bloque entregado de la reserva |
| `mode bpa` | BPA: bloques asignados bajo demanda, cada asignación registrada. Es el modo que recomienda Prisma |


:::warning
**En el BPA, el registro es la única prueba de quién usó un puerto.** Configure la exportación (`logging` en `cgnat`, vea [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5)). El `commit` no avisa cuando falta; quien dice si el equipo exporta es el `show cgnat logging`.

:::

# VRF

Una **VRF** es una tabla de enrutamiento separada dentro del mismo equipo, como si fueran routers diferentes.

| Comando | Argumento | Qué define |
|---------|-----------|------------|
| `vrf <n>` | `<0-4294967295>` | la VRF cuyos suscriptores atiende este pool; si falta = todas |
| `outside-vrf <n>` | `<0-4294967295>` | la VRF por donde sale el tráfico traducido; si falta = lo deja donde estaba |

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la visión general
* [Pool: timeouts y límites por suscriptor](/s/wiki-es/doc/pool-timeouts-y-limites-por-suscriptor-f6FdriPpPQ) — la página siguiente
