# commit check: verificar antes de aplicar

Esta página explica el `commit check`, el comando que responde *"¿esto pasa la validación?"* antes de aplicar. Úselo siempre antes de un `commit` en una ventana de mantenimiento.


:::info
**En pocas palabras:** el `commit check` verifica la candidata entera sin tocar el equipo. Dice cuántos suscriptores se remapearían y qué no logró verificar. Un `check` aprobado **no garantiza** que el `commit` vaya a pasar: el enrutamiento todavía decide cosas en el `commit`.

:::

# Ejemplo

```
prisma# [edit] commit check
```

Solo van al dataplane comandos de lectura. No cambia nada en el equipo.

# Dice quién se remapearía

Es la razón de ser de preguntar antes:

```
configuration check succeeds
  this change RE-MAPS subscribers that already have mappings
    194 of 256 subscribers move
    100.64.0.1 -> 200.150.0.9 port 1536-2047
    100.64.0.2 -> 200.150.0.10 port 1024-1535
  'commit' refuses this until it is asked for by name, with 'commit remap'
```

* La cuenta no es una estimación: la hace el dataplane, con las dos definiciones y la misma aritmética que correría después.
* No es un rechazo: el `check` no aplicó nada, así que no hay nada que rechazar. Es el aviso que el comando existe para dar. Quien rechaza es el `commit` común (vea [commit remap y commit diverge](/s/wiki-es/doc/commit-remap-y-commit-diverge-cambios-que-mueven-suscriptores-XtodAw4yMh)).
* Un cambio que no mueve a nadie no imprime nada de esto. Un aviso que aparece siempre es un aviso que nadie lee.

# Dice lo que no verificó

```
configuration check succeeds for CGNAT and the box's own configuration
  2 routing statement(s) have no grammar in this VTY and were not read at all
    'show configuration' marks them; they go to FRR exactly as typed
  routing statements are checked for structure only; FRR validates them at
  commit, and can still refuse one
```

* La cuenta es de las sentencias que el equipo pasó al enrutamiento sin leer.
* `show configuration` y `show this` muestran **cuáles** son, marcadas con `<- not checked`.
* El `commit` común no dice nada de esto, a propósito. Pasar sentencias es el caso normal aquí, y un aviso en cada commit se vuelve un aviso que nadie lee, incluido el aviso que importa: el de que el enrutamiento no guardó lo que se aplicó.

Antes, este comando decía solo *"configuration check succeeds"*, lo que prometía más de lo que había verificado. En una ventana de mantenimiento es esa frase la que decide si la persona sigue adelante.

# Lo que el `check` no garantiza: el enrutamiento

Cada sentencia de enrutamiento —prefix-list, route-map, vecinos BGP— se verifica con la gramática del propio enrutamiento **en el momento en que se escribe**, dentro del bloque en el que usted está. Una sentencia que el enrutamiento no acepta se rechaza ahí mismo, con sus palabras, y no entra nada en la candidata.

Lo que esa verificación no ve es lo que solo tiene sentido frente a la configuración entera, y eso el enrutamiento solo lo decide en el `commit`.


:::warning
**Un** `**commit check**` **aprobado no garantiza que el** `**commit**` **siguiente vaya a pasar.**

:::

Los rechazos del `commit` no son todos iguales:

| Tipo de rechazo | Qué queda aplicado |
|-----------------|--------------------|
| La mayoría: el bloqueo de SSH, un route-map que no existe, un pool que el dataplane rechazaría | nada: el equipo queda entero como estaba, y la candidata también |
| La lectura de vuelta del enrutamiento (el FRR recibió y no guardó) | **el resto del commit está en vigor**: el CGNAT y la configuración del propio equipo; la vuelta es `rollback 1`, y el propio mensaje lo dice |
| Una línea de **route-map** o de **lista** (prefix-list, community-list, as-path) que el daemon rechazó | nada: el commit **vuelve atrás solo** |

**Por qué route-map y lista vuelven atrás solos.** Una línea que el daemon rechazó después de que la verificación de sintaxis la aceptó queda en el texto de la configuración del enrutamiento, palabra por palabra, pero la cláusula corre sin ella —sin el `set`, o coincidiendo con más de lo que se escribió— en rutas reales. Por eso el `commit` lee lo que cada daemon que aplica el route-map está corriendo de verdad. Si ninguno corre la línea, rechaza, nombra la línea y vuelve a poner el estado anterior. Vale para el route-map que usted escribe y para el que compila la política:

```
error: FRR refused 1 line(s) of your route-maps and lists
      route-map OP permit 10: set extcommunity rt 65000:100 additive
error: commit failed; rolling back to the previous state
```

Un route-map usado al mismo tiempo por un vecino BGP y por una redistribución de OSPF puede tener `set community`: el OSPF no corre esa línea, el BGP sí, y el commit pasa.

# Próximo paso

* [commit remap y commit diverge: cambios que mueven suscriptores](/s/wiki-es/doc/commit-remap-y-commit-diverge-cambios-que-mueven-suscriptores-XtodAw4yMh)
