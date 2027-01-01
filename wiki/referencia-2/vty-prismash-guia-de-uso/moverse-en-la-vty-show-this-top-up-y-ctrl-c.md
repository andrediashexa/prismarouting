# Moverse en la VTY: show this, top, up y Ctrl-C

Esta página muestra cómo ver lo que usted ya escribió en el nivel actual y cómo moverse entre los niveles de la configuración sin perderse ni salir de ella.


:::info
**En pocas palabras:** `show this` muestra el nivel actual en la candidata. `top` va a la raíz, `up` sube un nivel, `exit` sale del nivel. `commit` funciona en cualquier nivel, y Ctrl-C nunca cierra la sesión.

:::

# Ejemplo comentado

Usted entra en un pool, vuelve a la raíz, entra en BGP y sube un nivel a la vez:

```
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/10
prisma# [edit nat / cgnat / pool residencial] top
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000] address-family ipv4 unicast
prisma# [edit ...r bgp 65000 / address-family ipv4 unicast] up
prisma# [edit router bgp 65000] top
prisma# [edit]
```

Observe el prompt: muestra cada bloque anidado, separado por `/`, con el más interno al final. Cuando queda demasiado largo, se corta por el principio (`...r bgp 65000`).

# Dónde estoy y qué ya escribí: `show this`

```
show this
```

Muestra la configuración del nivel en el que usted está, en la **candidata**:

| Dónde está usted | Qué aparece |
|------------------|-------------|
| dentro de un pool | el pool     |
| dentro de una interfaz | su bloque completo: direcciones, MTU, VLAN, lado del CGNAT, VRRP y las líneas de enrutamiento |
| dentro de `system` o de `dataplane` | ese nivel   |
| en la raíz del modo de configuración | la candidata completa |

# Moverse en la jerarquía: `top` y `up`

Estas palabras lo mueven **dentro** del modo de configuración. No salen de él y no tocan la candidata.

| Palabra | Qué hace |
|---------|----------|
| `top`   | va a la raíz del modo de configuración, desde cualquier profundidad |
| `up`    | sube un nivel |
| `up <n>` | sube `n` niveles |

Un pool, una interfaz, una cuenta y un bloque de FRR cuentan **un nivel cada uno**. Por eso `up` sirve para todos.

**Subir más niveles de los que existen se rechaza.** El equipo no "recorta" el pedido, porque subir menos o más de lo que usted pidió lo deja en un lugar que no escribió, y la próxima declaración caería ahí:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

# `commit` en cualquier nivel

`**commit**` **vale en cualquier nivel**, incluso dentro de un pool, de una cuenta y de un usuario SNMP. Después de él, usted sigue en el mismo bloque. Si la candidata aplicada ya no tiene ese bloque, el equipo lo lleva de vuelta a `[edit]` y avisa.

# Ctrl-C nunca cierra la sesión

| Cuando usted presiona Ctrl-C | Qué pasa |
|------------------------------|----------|
| en el prompt                 | descarta la línea que estaba escribiendo y muestra un prompt nuevo |
| durante un comando           | interrumpe el comando y devuelve el prompt |
| durante un `commit`, un `rollback` o una carga de configuración | se ignora: la pantalla muestra `^C`, y el commit termina y dice lo que hizo |

El último caso es a propósito: una configuración aplicada a medias es peor que una que tarda. Para salir de la sesión, use `exit` o Ctrl-D.

# Ver también

* [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC): la visión general de la VTY
* [Modos y prompts de la VTY](/s/wiki-es/doc/modos-y-prompts-de-la-vty-ImxH7Chsr4): la tabla de modos y prompts
* [Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos](/s/wiki-es/doc/descubrir-comandos-en-el-vty-el-las-abreviaturas-y-los-rechazos-5Ua7HWOTAy): qué escribir en cada nivel
