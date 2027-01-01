# El ? y el TAB: completar comandos, nombres y direcciones

Esta página muestra cómo usar el `?` y el TAB para descubrir qué escribir, sin memorizar comandos. Vale en cualquier nivel de la VTY.


:::info
**En pocas palabras:** TAB completa; `?` lista las opciones con una descripción. Donde la VTY espera un nombre, los dos ofrecen lo que el equipo realmente tiene. Después de `no`, ofrecen lo que está configurado ahí.

:::

# Las dos herramientas

| Tecla | Qué hace |
|-------|----------|
| **TAB** | completa el comando, o lista las opciones posibles en el punto en el que usted está |
| `?`   | muestra las opciones válidas en ese punto, cada una con su descripción |

Las dos son **contextuales**: dentro de un pool, `?` lista los campos del pool, no los comandos globales.

# Nombres: el equipo ofrece lo que tiene

Donde la VTY espera un **nombre**, el `?` y el TAB completan con lo que existe:

```
prisma# [edit] interface ?
  enp1s0  interface (up)
  enp2s0  interface (up)
  <interface>, or a name that creates one
```

Debajo de la sugerencia aparece una nota que indica qué nombres **crean** una interfaz:

| Nombre | Qué crea |
|--------|----------|
| `<padre>.<tag>` | una subinterfaz VLAN |
| `loop<n>` | un loopback |
| `ae<n>` | un bundle LACP (varios puertos que actúan como uno) |

Cualquier otro nombre que el equipo no tenga se rechaza en el `commit`.

De dónde viene cada lista:

| Qué completa | De dónde viene |
|--------------|----------------|
| interfaces   | del **dataplane** (la parte que reenvía los paquetes), con el estado de cada una. El `local0` y el TAP de cada par con Linux quedan fuera: no son interfaces que se configuren |
| pools, cuentas, usuarios SNMP, prefix-lists, route-maps, vecinos y peer groups | de la **candidata**: completan lo que usted está editando, no solo lo que ya pasó por commit |

La completación **ignora mayúsculas y minúsculas** e inserta siempre la forma de la máquina: `ENS19` y `Ens19` se completan como `enp2s0`.


:::info
Una fuente que no responde (el dataplane caído, por ejemplo) simplemente no ofrece nada y deja la sugerencia `<interface>` en su lugar. Una VTY que se vuelve inútil cuando el dataplane cae no sirve para repararlo.

:::

# Quitar lo que está configurado: `no` + TAB

Después del `no`, el TAB completa **lo que está configurado ahí**, palabra por palabra, y el valor viene completo. Quitar es escribir exactamente lo que existe, y es ahí donde la completación más ayuda.

| Dónde | Qué escribir | Qué ofrece el TAB |
|-------|--------------|-------------------|
| dentro de una interfaz | `no ipv4 address <TAB>` | la dirección que tiene |
| en `router bgp` | `no neighbor <TAB>` | la sesión configurada |
| en un pool | `no prefix-outside <TAB>` | su prefijo        |
| en la raíz | `no user <TAB>` | las cuentas       |

En `router bgp`, `no neighbor X` quita el vecino y todas sus líneas, incluidas las de las address-families. Un peer-group que todavía tiene miembros se rechaza, con los miembros nombrados.

Lo que el equipo se niega a quitar no se ofrece: un puerto físico, la cuenta `root`, la VRF del backplane. Y el `no hostname` nunca lleva el nombre.

# Palabras opcionales y el fin del comando: `<Enter>`

Después de un argumento posicional, las palabras opcionales se completan una a una. Ejemplo en una ruta estática, con el next-hop ya escrito:

```
prisma# [edit router static] 10.77.0.0/16 next-hop 10.9.9.2 ?
  bfd          optional
  description  optional
  distance     optional
  tag          optional
  <Enter>      the command is complete: Enter runs it
```

* `d<TAB>` completa la opcional que empieza con `d`.
* La opcional que ya está en la línea desaparece de la lista.
* Después de la palabra clave viene la sugerencia de su valor (`<1-255>`).
* La línea `<Enter>` aparece en el `?` y en el TAB doble cuando el comando ya está completo, junto con las opcionales, si las hay.

Lo mismo vale para BGP (`network`, `aggregate-address`, `maximum-prefix`), OSPF, IS-IS, route-map y para el `logging` del CGNAT.

El mensaje "(no known options here; the command is passed to FRR)" queda solo para lo que la VTY de verdad no conoce.

# Direcciones

| Dónde | Qué completa |
|-------|--------------|
| next-hop de una ruta estática | los vecinos que resolvió el dataplane, los vecinos BGP y los next-hops que otras rutas ya usan (solo los que están en una red de alguna interfaz), además de `blackhole`, `reject` y `Null0` |
| `listen-address` de `ssh`, `snmp` y `api` | las direcciones del propio equipo |
| donde no hay nada que ofrecer | la sugerencia del formato: `<A.B.C.D/M>`, `<X:X::X:X/M>`, `<A.B.C.D\|X:X::X:X>` |

# Próximo paso

[Qué lista el ? en cada nivel](/s/wiki-es/doc/que-lista-el-en-cada-nivel-4T1vI9npBy)
