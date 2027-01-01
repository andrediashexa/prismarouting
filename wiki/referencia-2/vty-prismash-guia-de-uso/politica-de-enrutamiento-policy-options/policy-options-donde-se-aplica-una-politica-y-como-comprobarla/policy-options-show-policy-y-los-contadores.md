# policy-options: show policy y los contadores

Esta página muestra cómo ver las políticas que tiene el equipo, dónde está vigente cada una y cuántas rutas coincidieron con cada term. Úsela antes del `commit`, para revisar, y después, para confirmar que la política está tomando lo que debe.


:::info
**En pocas palabras:** `show policy` lista las políticas y dónde están aplicadas. `show policy <política>` muestra los terms y, en cada lugar, los contadores de cuántas rutas coincidieron con cada term. En modo de configuración lee la candidata, lo que usted todavía no aplicó.

:::

# Los comandos de verificación

| Comando | Modo | Qué muestra |
|---------|------|-------------|
| `show policy` | operativo y configuración | Cada política, cuántos terms tiene y dónde la aplica el enrutamiento vigente. |
| `show policy <política>` | operativo y configuración | Lo mismo, con los terms tal como se escribieron y, en cada lugar donde se aplica, cuántas rutas coincidieron con cada term. |
| `test policy <política> <prefijo>` | operativo | Qué hace la política con una ruta para ese prefijo, term por term. |
| `test policy <política> route <prefijo> ... [at <uso>]` | operativo | Lo mismo para una ruta que usted describe (communities, AS-path, vecino, MED y el resto), en el lugar donde se usa la política, con la ruta después de los `set`. |
| `test policy <política> rib <prefijo> ... [at <uso>]` | operativo | Lo mismo para la ruta que tiene el equipo. |
| `show policy route <prefijo> [vrf <nombre>]` | operativo y configuración | Qué política decidió una ruta que tiene el equipo, en cada lugar por donde pasó, junto a lo que hizo el enrutamiento. |

En el modo operativo, los comandos leen la política aplicada. En modo de configuración, `show policy` lee la **candidata**: lo que usted está escribiendo y todavía no aplicó. Los `test policy` están en [policy-options: simular con test policy](/s/wiki-es/doc/policy-options-simular-con-test-policy-QTZFaGnKQ4) y el `show policy route` en [policy-options: qué política decidió esta ruta](/s/wiki-es/doc/policy-options-que-politica-decidio-esta-ruta-AQ4bU118qZ).

# `show policy`: dónde está cada política

```
prisma> show policy
policy-statement SAIDA
  terms: 2
  applied: neighbor 10.0.0.2 export, ospf export
```

La línea `applied:` indica cada lugar. Los demás lugares aparecen de la misma forma:

* `neighbor 10.0.0.2 default-originate`
* `network 10.40.0.0/24`
* `aggregate-address 10.30.0.0/16 policy` o `suppress-policy`
* `neighbor 10.0.0.2 advertise` y, para la condición, `neighbor 10.0.0.2 advertise non-exist`
* `table-policy`, `fib-policy static`, `ospf default-information`, `vrf-import`

Otras lecturas:

* Una política escrita y todavía no usada en ningún lugar dice `applied: nowhere in the running routing`.
* Una política en una cadena aparece con la cadena completa: `neighbor 10.0.0.2 import [ BOGONS CLIENTES ]`.
* El `default-action`, cuando existe, aparece antes de los terms.

# Cuántas rutas coincidieron con cada term

`show policy <política>` termina con los contadores: en cada lugar donde se aplica la política, cuántas rutas coincidieron con cada term.

Vienen del propio enrutamiento. El proceso que ejecuta ese uso cuenta cuántas veces coincidió cada cláusula: `bgpd` en BGP, `ospfd` e `isisd` en la exportación hacia el IGP, `zebra` en la `fib-policy`. El equipo devuelve cada cláusula al term, y a la política dentro de la cadena, de donde vino:

```
prisma> show policy UP
policy-statement UP
  terms: 3
  ...
  applied: neighbor 10.0.0.2 import [ UP TAIL ]
  hits, the routes each term matched, by FRR's counters:
    neighbor 10.0.0.2 import
      bgpd, route-map PO-UP+TAIL-IN
              1  UP term cust
              1  UP term black
              1  UP term bogon
              1  TAIL term t
              1  no term decided: the use's default, accept
  a hit is a clause that matched a route, each time the daemon ran the map: a
  route evaluated again - a soft reset, a change - counts again. One route-map
  serves every place it is applied, and they share its counts.
```

Tres cosas para leerlo bien:

* **Cuenta coincidencias, no rutas.** Una ruta evaluada de nuevo (un soft reset, una actualización del vecino) cuenta de nuevo. El número sube con las rutas, pero no es el tamaño de la tabla.
* **Dos lugares que aplican la misma política comparten el contador.** Dos vecinos con `import UP` son una sola cuenta; la lista de lugares aparece encima de ella.
* `-` **y** `no counter` **no son cero.** `-` es un term que no existe en ese uso (un `from protocol` de otro protocolo, por ejemplo). `no counter` es un proceso que no respondió por esa política: no está en ejecución, o no la tiene.


:::warning
**Compruebe con** `show policy <política>` **y** `test policy` **antes del** `commit`. Una política aplicada en un vecino decide lo que lleva la sesión: un term que no hace lo que usted pensaba tira o filtra de más prefijos en toda la sesión.

:::

# Próximo paso

* [policy-options: simular con test policy](/s/wiki-es/doc/policy-options-simular-con-test-policy-QTZFaGnKQ4) — ver qué hace la política con una ruta, term por term
