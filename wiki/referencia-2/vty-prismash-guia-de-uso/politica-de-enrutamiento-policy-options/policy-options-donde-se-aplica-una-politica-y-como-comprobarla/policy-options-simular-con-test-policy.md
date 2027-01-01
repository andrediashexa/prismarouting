# policy-options: simular con test policy

Esta página muestra cómo simular una política antes de confiar en ella: solo con un prefijo, con una ruta que usted describe, o con una ruta que el equipo ya tiene. El `test policy` existe en el modo operativo y prueba la política aplicada.


:::info
**En pocas palabras:** `test policy <política> <prefijo>` es la prueba rápida. `... route <prefijo> <atributos> at <uso>` describe la ruta completa y muestra cómo sale después de los `set`. `... rib <prefijo>` usa la ruta que tiene el equipo. La simulación nunca adivina: lo que no sabe, dice que lo supuso.

:::

# Probar solo con el prefijo

`test policy` recorre los terms en orden y se detiene en el que decide:

```
prisma> test policy SAIDA 203.0.113.0/24
  term 10: accept (set as-path-prepend 65000 65000)
      matches
result: accept (set as-path-prepend 65000 65000), by term 10
```

La prueba parte solo del prefijo:

* `from family` lo responde por el prefijo.
* Una condición que el prefijo solo no responde (community, large o extended community, as-path, protocolo, tag, métrica, vecino, origin, preferencia local, siguiente salto, validación RPKI, VRF de origen, política llamada) no se adivina. El term aparece como "decide, si la ruta tiene eso", y la prueba sigue como si no lo tuviera, para que usted vea los dos caminos.

Cómo termina el resultado:

| Situación | Última línea |
|-----------|--------------|
| Un term decide | `result: accept ...` o `reject`, `by term <term>` |
| Un term con `then next policy` | `result: next policy, by term <term>` |
| Una política con `default-action` | `result: reject, by the policy's default-action` (o `accept`) |
| Ningún term decide y no hay `default-action` | `result: no term decided it`, con el comportamiento por defecto de cada lugar |

El último caso:

```
prisma> test policy SAIDA 198.51.100.0/24
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: if the route's community match: reject
      the prefix alone does not say
result: no term decided it
    on a BGP neighbor that is accepted; exported into OSPF or IS-IS it is not
    as a network, aggregate-address, table or FIB policy it is accepted; as the
    routes an origination, a suppression or a conditional advertisement waits
    for, it is not
    imported into a VRF, by vrf-import, it is not
```

# Probar con una ruta descrita: `test policy ... route`

En lugar de solo el prefijo, describa la ruta e indique dónde está la política.

```
prisma> test policy UP+TAIL route 203.0.113.0/24 neighbor 10.0.0.2 community 65001:10 as-path 65001
at import: UP+TAIL
  bgpd, route-map PO-UP+TAIL-IN
  the route: as described: a list not given is none, a value not given is not
  known
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10
    large-community (none)
    extended-community (none)
    as-path 65001
  UP term cust: match
      then accept
result: accept, by UP term cust
  the route after the sets:
    prefix 203.0.113.0/24
    neighbor 10.0.0.2
    community 65001:10 65000:538
    large-community (none)
    extended-community (none)
    as-path 65001
    local-preference 200
```

Lo que usted puede describir: `neighbor`, `community`, `large-community`, `extended-community`, `as-path`, `origin`, `local-preference`, `med`, `tag`, `next-hop`, `validation-state`, `source-vrf` y `weight`.

* Las listas van separadas por coma, sin espacio: `community 65001:10,65001:20`, `as-path 65001,64512`.
* Una cadena se prueba con el nombre de las políticas unido por `+`: `UP+TAIL`.

## El lugar de la prueba: `at`

El `at` indica en qué uso: `import` (el predeterminado), `export`, `default-originate`, `network`, `aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`, `ospf-default`, `isis-default`, `ospf <protocolo>`, `isis <protocolo>` y `fib <protocolo>`.

Esto cambia la respuesta:

* lo que pasa con la ruta que ningún term decidió;
* con qué coincide un `from protocol`;
* qué `set` valen allí: un `set` que ese uso ignora aparece como "changes nothing here".

## Cómo decide la simulación

* Sigue el orden y las reglas del enrutamiento: la cadena, el `then next policy`, el `default-action`, el `from policy` (cuyo rechazo rechaza la ruta; en un term `then reject`, lo que ella acepta se rechaza y lo que ella rechaza sigue).
* Una lista que usted no describió está vacía.
* Un valor que usted no dio es **desconocido**, y el term que lo necesita no se adivina: la respuesta dice que supuso que no coincidió, y que vale solo si no coincide.


:::warning
**Validación RPKI sin caché.** Sin un caché RPKI sincronizado, el enrutamiento no coincide con **ningún** estado de validación, ni siquiera `unknown`. La simulación lo dice cuando no se conoce el estado de la ruta, y una ruta leída del equipo sin estado RPKI no coincide con ningún `from validation-state`, como en el enrutamiento.

:::

# Probar con una ruta que tiene el equipo: `test policy ... rib`

`test policy <política> rib <prefijo> [vrf <nombre>] [neighbor <dirección>] [at <uso>]` lee la ruta del equipo en lugar de que usted la describa.

| Uso | Qué ruta se lee | Qué significan `neighbor` y `vrf` |
|-----|-----------------|-------------------------------|
| Exportación hacia IGP y `fib-policy` | La ruta del protocolo del uso en la tabla del enrutamiento | —                             |
| `import` | El camino que vino del `neighbor` (o el del mejor camino) | De quién vino la ruta         |
| `export` | El mejor camino de BGP | A quién va la ruta            |
| `vrf-import` | El mejor camino de BGP | El `vrf` es la VRF **de donde** viene la ruta |

**El cuidado con el** `**import**`**.** Lo que el equipo guarda de una ruta importada ya pasó por la política. Para probar el `import`, el equipo deshace lo que se puede deshacer e indica el resto:

* lo que la política aplicada puede cambiar se toma de la copia que envió el vecino, cuando existe. Solo existe con `neighbor <dirección> soft-reconfiguration inbound`;
* las communities que la política solo agrega se quitan;
* lo que no se puede saber queda desconocido, y la respuesta indica qué atributo;
* una ruta que el `import` rechazó solo se puede probar con `soft-reconfiguration inbound`, y sin sus communities, que esa copia no guarda.

# Próximo paso

* [policy-options: qué política decidió esta ruta](/s/wiki-es/doc/policy-options-que-politica-decidio-esta-ruta-AQ4bU118qZ) — explicar una ruta real, lugar por lugar
