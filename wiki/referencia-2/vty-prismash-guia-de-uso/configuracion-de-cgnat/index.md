# Configuración de CGNAT

Esta página muestra dónde está cada comando de CGNAT en la VTY y cómo moverse entre los niveles. Es para quien va a crear o ajustar el CGNAT de un equipo por la línea de comandos.


:::info
**En pocas palabras:** usted entra en `nat` y luego en `cgnat`. Ahí están los pools, el registro (logging) y los timeouts. El lado de cada puerto (`inside` u `outside`) va en el bloque de la propia interfaz.

:::

# Primero, los conceptos

* **CGNAT** es la traducción que pone a muchos suscriptores con dirección privada detrás de pocas direcciones públicas.
* **Pool** es el conjunto que usted define: qué direcciones privadas (los suscriptores) salen por qué direcciones públicas, y con qué reglas.
* **Bloque de puertos** es un rango continuo de puertos de una dirección pública (por ejemplo, 1024 a 1535) entregado a un suscriptor. En lugar de registrar cada conexión, el equipo registra el bloque.
* **Dataplane** es la parte del equipo que reenvía los paquetes. **Worker** es un núcleo del procesador dedicado a ese trabajo.

Los campos de dentro de un pool, y la diferencia entre los modos BPA y determinístico, están en [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).

# Ejemplo completo

Usted crea un pool y marca el puerto de los suscriptores. Note que el prompt siempre muestra en qué nivel está:

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/22
prisma# [edit nat / cgnat / pool residencial] exit
prisma# [edit nat / cgnat] top
prisma# [edit] interface enp1s0
prisma# [edit interface enp1s0] cgnat inside
```


1. `configure` entra en el modo de configuración.
2. `nat` y luego `cgnat` bajan hasta el nivel del CGNAT.
3. `pool residencial` crea el pool (o entra en él, si ya existe).
4. `prefix-inside` dice quiénes son los suscriptores del pool.
5. `exit` vuelve a `cgnat`; `top` va directo a la raíz.
6. En el bloque de la interfaz, `cgnat inside` dice que los suscriptores llegan por ella.

`?` y TAB ofrecen solo lo que vale en el nivel en que usted está. En `nat` aparecen `cgnat` y `nat64`. En `cgnat` aparecen `pool`, `interface`, `logging`, `timeout` y el resto de esta página.

# Moverse entre los niveles

| Comando | Adónde va a parar |
|---------|-------------------|
| `exit`  | un nivel arriba: del pool a `cgnat`, de `cgnat` a `nat`, de `nat` a la raíz |
| `up`    | un nivel arriba, igual que `exit` |
| `up <n>` | `n` niveles arriba de una vez |
| `top` o `end` | la raíz del modo de configuración, desde cualquier nivel |

* `commit` (con todas sus variantes) y `show` funcionan en cualquier nivel, incluso dentro de un pool. No hace falta salir para aplicar. Después del `commit` usted sigue en el nivel en que estaba.
* `rollback` funciona en `nat` y en `cgnat`. Dentro de un pool, ejecute `exit` antes.
* `ping`, `traceroute` y `mtr` también responden en cualquier nivel.

En `nat` existen solo dos niveles: `cgnat`, para los pools con lado interno IPv4, y `nat64`, para los pools NAT64 (lado interno IPv6). Cualquier otra cosa se rechaza:

```
prisma# [edit nat] pool x
error: under 'nat' there is 'cgnat' and 'nat64'
    each enters its level; 'exit' leaves 'nat'
```


:::warning
**La forma de una sola línea ya no existe.** `nat cgnat pool residencial`, `nat cgnat interface enp1s0 inside` y la grafía más antigua `cgnat pool ...` se rechazan en el prompt y también en un archivo guardado:

```
prisma# [edit] nat cgnat pool residencial
error: the one-line CGNAT form is gone
    enter 'nat', then 'cgnat', and type the rest there: 'pool <name>',
    'interface <name> inside', 'logging ...'
```

Un equipo cuyo archivo guardado todavía tiene esa forma rechaza el archivo entero en el arranque. Después de actualizar, y **antes de reiniciar**, ejecute `save`: graba lo que está corriendo ya en la forma nueva. [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) lo explica.

:::

# Qué hay en `cgnat`

## Pools e interfaces

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `pool <nombre>` | `<word>`  | crea o edita un pool (entra en el pool) |
| `no pool <nombre>` |           | elimina un pool |
| `interface <if> inside\|outside` |           | habilita CGNAT en una interfaz, del lado interno o externo (la forma antigua; hoy se escribe en el bloque de la interfaz) |
| `no interface <nombre>` |           | deshabilita CGNAT en la interfaz (la forma antigua; hoy es `no cgnat` en el bloque de la interfaz) |

## Bloques, sesiones y memoria

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `block-holddown <s>` | `<1-4294967295>` | segundos que un bloque queda reservado después de quedar ocioso |
| `rebalance enable\|disable` |           | deja que un worker cuya porción de un pool dinámico se agotó tome prestado un bloque de la porción de otro worker; desactivado por defecto |
| `session-table buckets <n> memory <MB>` |           | cuántos buckets (los "cajones" de la tabla de sesiones) tiene la tabla; el número de `memory` no dimensiona nada. Vale solo antes del primer pool: con la tabla ya creada, el dataplane lo rechaza |
| `memory` | `<GB>`    | la memoria dada a las sesiones del CGNAT, en GB enteros; vale a partir del próximo reinicio, y `show cgnat memory` dice si ya está en vigor |

## Timeouts, registro e identidad

| Comando | Qué hace |
|---------|----------|
| `timeout <tipo> <segundos>` | timeouts globales ([CGNAT: timeouts globales](/s/wiki-es/doc/cgnat-timeouts-globales-BPvVGjENRM)) |
| `logging ...` | exportación de los eventos de bloque (IPFIX o syslog) |
| `identity ...` | de dónde lee el equipo quién estaba en una dirección privada, para ponerlo en el registro |

# Páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [CGNAT: habilitar en la interfaz y cómo graba el equipo](/s/wiki-es/doc/cgnat-habilitar-en-la-interfaz-y-como-graba-el-equipo-0rebCMtTET) | Cómo marcar el puerto de los suscriptores y el de salida, y cómo aparece el bloque en el `show running-config` |
| [CGNAT: exportar el registro (IPFIX y syslog)](/s/wiki-es/doc/cgnat-exportar-el-registro-ipfix-y-syslog-yhWJdFYGfI) | Cómo enviar los eventos de bloque a un colector, por UDP, TCP o syslog |
| [CGNAT: quién estaba en la dirección (identity)](/s/wiki-es/doc/cgnat-quien-estaba-en-la-direccion-identity-5OgcRt1bxF) | Cómo poner la identidad del suscriptor dentro del registro |
| [CGNAT: timeouts globales](/s/wiki-es/doc/cgnat-timeouts-globales-BPvVGjENRM) | Cuánto tiempo queda en la tabla una sesión inactiva, y los mínimos de las RFC |
| [CGNAT: préstamo de bloques entre workers (rebalance)](/s/wiki-es/doc/cgnat-prestamo-de-bloques-entre-workers-rebalance-dVE5smH9AH) | Cuándo activar el `rebalance` y qué cuesta |

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — los campos de dentro del pool
* [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — desde cero hasta el primer suscriptor traducido
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo aplicar lo que se configuró aquí
