# policy-options: qué se rechaza

Todo lo que `commit` rechaza en una política de enrutamiento, con el mensaje de cada rechazo. Esta página forma parte de [Política de enrutamiento (policy-options)](/s/wiki/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).

# Lo que se rechaza

Todo lo que está abajo se rechaza **en el prompt**, y nada se guarda en la candidata.

| Usted escribió | El equipo dice |
|----------------|----------------|
| un nombre con un carácter fuera de lo permitido o con más de 32 | `prefix-list '<nombre>': not a name` (o el tipo que sea), y debajo `a name is letters, digits, '.', '_' and '-', at most 32 characters`; el prompt sigue en el nivel en que estaba |
| `10.0.0.1/8` en una lista o en un `route-filter` | `'10.0.0.1/8' is not a network (address/length, host bits zero)` |
| `community C members 70000:1` | `'70000:1' is not a community: ASN:value, each 0-65535` |
| una expresión de as-path que no compila | `the expression does not compile`, con el motivo |
| `from route-filter 10.0.0.0/8 between` | `route-filter: exact, orlonger, longer or upto /<length>` |
| `from route-filter 10.0.0.0/8 upto /4` | `the length is between 8 and 32` |
| `from protocol rip` | `from protocol: bgp, ospf, isis, static, direct or kernel` |
| `from metric 99999999999` | `from metric <0-4294967295>` |
| una condición que no existe | `from:` seguido de la lista de condiciones |
| `large-community L members 1:2` | `'1:2' is not a large community: ASN:value:value, each 0-4294967295` |
| `extended-community E members xx:1:2` | `'xx:1:2' is not an extended community: rt:<asn>:<value> or soo:<asn>:<value>, or an address in place of the ASN` |
| `from family ipx`, `from origin bgp`, `from validation-state good` | la lista de lo que acepta la condición |
| `set extended-community delete E` | `set extended-community add\|set <name>`: el enrutamiento no quita extended communities por lista |
| `then next hop` | `then: accept, reject, next term or next policy; a change to the route is 'set ...'` |
| un segundo `from policy` en el mismo term | `a term calls one policy` |
| `neighbor ... import [ A A ]` o dos nombres sin corchetes | `usage: neighbor <peer> import\|export <policy> \| [ <policy>... ]` |
| `set next-hop self` en una política aplicada como `import`, `set next-hop peer-address` como `export`, `set metric-type` fuera de un `export` hacia OSPF | `this policy cannot be applied as import; nothing staged` (o `export`), con una línea por term culpable |
| una acción que no existe | `set:` seguido de la lista de acciones |
| `set src` en una política aplicada fuera de una `fib-policy` | `cannot be applied on network; nothing staged` (o donde sea), y debajo `set src is for a fib-policy` |
| en una `fib-policy`, un `set` que no es `src`; en una `table-policy`, uno que no es `metric` ni `next-hop`; en una `suppress-policy` o en un `advertise`, cualquier `set` | `set <acción> does nothing on <dónde>`, con lo que acepta ese lugar |
| `aggregate-address ... summary-only suppress-policy ...` | `summary-only suppresses every more specific route, and suppress-policy the ones it accepts: one or the other` |
| `fib-policy connected ...`, o uno de los comandos nuevos escrito a medias | `not how this statement is typed; nothing staged`, y debajo la forma correcta |
| `from protocol` en una política del `default-information` | `from protocol has nothing to match on ospf default-information` (o `isis`) |
| `set next-hop abc` | `set next-hop: 'abc' is not an address` |
| `no` de algo que no existe | `policy-options has no such statement; nothing removed`, con la declaración |
| `neighbor ... import` o `export` de una política que no existe, o `export` en un IGP | `no policy-statement named <nombre>` |
| una `route-map` o lista con nombre que empieza por `PO-` | `the PO- names belong to policy-options; nothing staged` |
| en el `commit`, un term que cita una `prefix-list`, `community`, `large-community`, `extended-community`, `as-path` o política que no existe | `policy-statement <política> term <term>: no prefix-list <lista>` (o el tipo que sea); no se aplica nada |
| en el `commit`, `set next-hop discard` en el `import` de un vecino eBGP directo sin `disable-connected-check` | `set next-hop discard is not resolved on a single-hop eBGP neighbor: add 'neighbor <vecino> disable-connected-check', or the route is never installed and its traffic is forwarded` |
| en el `commit`, políticas que se llaman en círculo con `from policy` | `policy-statement <política>: from policy reaches itself again` |
| en el `commit`, un term `then reject` con `from policy X`, cuando X tiene un term con `from policy` que no es `then accept` | `policy-statement <política> term <term>: then reject with from policy X, and ...` |
| en el `commit`, dos cosas que el compilador nombraría igual en FRR: una política llamada `X-SUB` o `X-NOT` junto al mapa que llama `from policy X`, un term `1-Ta` de la política `X` junto al term `a` de la política `X-T1`, una comunidad borrada con el mismo nombre de la lista de un term | `policy-statement <política>: <uno> and <otro> compile to the same FRR route-map <nombre>; FRR keeps one object per name, so rename one of them` (o la lista que sea) |
| `vrf-import prisma-bp ...`, o un `vrf-import` dentro del `router bgp <asn> vrf prisma-bp` | `prisma-bp is a VRF of the box's own: no route leaks out of it` (o `into it`) |
| `vrf-import red` dentro del `router bgp <asn> vrf red` | `a VRF does not import from itself (red)` |
| `vrf-import` fuera de `address-family ipv4 unicast` o `ipv6 unicast` | `a VRF imports per address family` |
| `vrf-import <vrf> policy B` en una familia que ya importa mediante la política A, o `vrf-import <vrf>` sin política | `this address family imports through policy A`, y debajo la forma correcta |
| `set next-hop` o `set extended-community` en una política de `vrf-import`; `from neighbor` en ella | `set next-hop does nothing on vrf-import` (o la acción que sea), con lo que ella acepta; `from neighbor matches nothing on vrf-import` |
| `no vrf-import <vrf>` de una importación que la familia no tiene | `nothing removed`, y debajo `this address family does not import <vrf>` |
| `from source-vrf` en una política aplicada fuera de un `vrf-import` | `from source-vrf is for a vrf-import, where a route is leaked` |
| en el `commit`, un term con más de 10 combinaciones | `more than 10 combinations of neighbor, origin, local-preference, next-hop, validation-state and source-vrf; split it into terms` |
| en el `commit`, una línea en que se tradujo la política que el daemon que la aplica rechazó, aunque la sintaxis pasó | `FRR refused <n> line(s) the routing policy compiled to`, con la política, el term y la línea; el commit se deshace y el equipo vuelve al estado anterior |

## Lo que solo existe en BGP, exportado a un IGP

Una ruta de OSPF o de IS-IS no tiene community, AS-path, preferencia local ni siguiente salto de BGP. Un term que habla de esas cosas se rechaza en el momento del `export`: el equipo responde `this policy cannot be exported into isis; nothing staged` (o `ospf`) y, debajo, una línea por term culpable, indicando el term y lo que en él `is for BGP routes`.

Lo que cuenta como exclusivo de BGP: `from community`, `from as-path`, `from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from large-community`, `from extended-community`, `from validation-state`, `from source-vrf`, `set local-preference`, `set community`, `set large-community`, `set extended-community`, `set as-path-prepend`, `set as-path`, `set med`, `set weight`, `set origin` y `set next-hop`. Vale también para las políticas que la exportada llama con `from policy` o que vienen después de ella en la cadena. El rechazo existe porque ignorar la condición en silencio exportaría justamente lo que el term se escribió para retener. Si la misma lógica sirve para ambos, escriba dos políticas: una para el vecino BGP y otra para el IGP.


:::warning
**Verifique con** `**show policy <política>**` **y** `**test policy**` **antes del** `**commit**`**.** Una política aplicada en un vecino decide lo que transporta la sesión: un term que no hace lo que usted pensaba corta o filtra hacia afuera prefijos en toda la sesión. El term puede escribirse antes de la lista que cita, pero el `commit` rechaza un term que cita una lista que no existe. Una `prefix-list` que existe y está **vacía** no coincide con ninguna ruta: el term que depende solo de ella no toma nada. Y recuerde que, en un vecino BGP, lo que ningún term decide se **acepta**; para anunciar solo lo que dicen las listas, termine la política con un term que rechace el resto.

:::

## Cuántas rutas coincidieron con cada term

`show policy <política>` termina con los contadores: en cada lugar donde se aplica la política, cuántas rutas coincidieron con cada term. Vienen del propio enrutamiento (el proceso que ejecuta ese uso, `bgpd` en BGP, `ospfd` e `isisd` en la exportación al IGP, `zebra` en la `fib-policy`, cuenta cuántas veces coincidió cada cláusula), y el equipo devuelve cada cláusula al term, y a la política dentro de la cadena, de donde vino:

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

Tres cosas para leerlo correctamente:

* **Cuenta coincidencias, no rutas.** Una ruta evaluada de nuevo (un soft reset, una actualización del vecino) cuenta de nuevo. El número sube con las rutas, pero no es el tamaño de la tabla.
* **Dos lugares que aplican la misma política comparten el contador.** Dos vecinos con `import UP` son una sola cuenta; la lista de lugares aparece encima de ella.
* `**-**` **y** `**no counter**` **no son cero.** `-` es un term que no existe en ese uso (un `from protocol` de otro protocolo, por ejemplo). `no counter` es un proceso que no respondió por esa política: no está en ejecución, o no la tiene.

## Probar con una ruta descrita: `test policy ... route`

En lugar de solo el prefijo, describa la ruta e indique dónde está la política: `neighbor`, `community`, `large-community`, `extended-community`, `as-path`, `origin`, `local-preference`, `med`, `tag`, `next-hop`, `validation-state`, `source-vrf` y `weight`. Las listas van separadas por coma, sin espacio: `community 65001:10,65001:20`, `as-path 65001,64512`. Una cadena se prueba con el nombre de las políticas unido por `+`: `UP+TAIL`.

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

El `at` indica en qué uso: `import` (el valor por defecto), `export`, `default-originate`, `network`, `aggregate`, `suppress`, `advertise`, `condition`, `table`, `vrf-import`, `ospf-default`, `isis-default`, `ospf <protocolo>`, `isis <protocolo>` y `fib <protocolo>`. Eso cambia la respuesta: qué pasa con la ruta que ningún term decidió, con qué coincide un `from protocol`, y qué `set` valen allí; un `set` que ese uso ignora aparece como "changes nothing here".

La simulación sigue el orden y las reglas del enrutamiento: la cadena, el `then next policy`, el `default-action`, el `from policy` (cuyo rechazo rechaza la ruta; en un term `then reject`, lo que ella acepta se rechaza y lo que ella rechaza sigue). Una lista que usted no describió está vacía; un valor que usted no dio es **desconocido**, y el term que lo necesita no se adivina: la respuesta dice que supuso que no coincidió, y que vale solo si no coincide.

**Validación RPKI sin caché.** Sin un caché RPKI sincronizado, el enrutamiento no coincide con **ningún** estado de validación, ni siquiera `unknown`. La simulación lo indica cuando el estado de la ruta no se conoce, y una ruta leída del equipo sin estado RPKI no coincide con ningún `from validation-state`, igual que en el enrutamiento.

## Probar con una ruta que tiene el equipo: `test policy ... rib`

`test policy <política> rib <prefijo> [vrf <nombre>] [neighbor <dirección>] [at <uso>]` lee la ruta del equipo en lugar de que usted la describa: la ruta del protocolo del uso en la tabla de enrutamiento para una exportación a IGP y una `fib-policy`, y el mejor camino de BGP para el resto. En el `import`, es el camino que vino del `neighbor` (o el del mejor camino); en el `export`, el `neighbor` es a quién va la ruta; en el `vrf-import`, el `vrf` es la VRF **de donde** viene la ruta.

Lo que el equipo guarda de una ruta importada ya pasó por la política. Para probar el `import`, el equipo deshace lo que se puede deshacer e indica el resto:

* lo que la política aplicada puede cambiar se toma de la copia que envió el vecino, cuando existe, y solo existe con `neighbor <dirección> soft-reconfiguration inbound`;
* las communities que la política solo agrega se retiran;
* lo que no se puede saber queda desconocido, y la respuesta indica qué atributo;
* una ruta que el `import` rechazó solo puede probarse con `soft-reconfiguration inbound`, y sin sus communities, que esa copia no guarda.

## Qué política decidió esta ruta: `show policy route`

El enrutamiento no guarda qué term decidió cada ruta, solo cuántas rutas coincidieron con cada term. `show policy route <prefijo>` responde con lo que se puede saber: en cada lugar por donde pasó la ruta, el term que decidió, **simulado** como en `test policy ... rib`, y al lado lo que el enrutamiento hizo de verdad: el camino en la tabla de BGP, el anuncio al vecino, la ruta en la tabla de enrutamiento y en el reenvío, el LSA externo de OSPF:

```
prisma> show policy route 203.0.113.0/24
route 203.0.113.0/24
  neighbor 10.0.0.2 import: UP+TAIL
    simulated: accept, by UP term cust
    FRR: the path from 10.0.0.2 is in the BGP table: accepted
  table-policy: TBL
    simulated: accept, by no term: the default of the use
    FRR: zebra holds it from BGP
  fib-policy bgp: FIB
    simulated: accept, by term c
    FRR: zebra installed it
  ospf export, from bgp: OEXP
    simulated: accept, by term c
    FRR: ospfd originates it, as external
  neighbor 10.2.0.2 export: DN
    simulated: accept, by term mine
    FRR: advertised to 10.2.0.2
```

Si la simulación y el enrutamiento no coinciden, la línea lo indica; si la simulación tuvo que suponer algo que no sabía, también indica que la respuesta del enrutamiento es la que vale. Una ruta que el vecino envió con el propio AS del equipo en el camino es descartada por BGP antes de cualquier política, y aparece así, y no como rechazo de la política. El origen del default, el anuncio condicional y la supresión de un agregado no tratan sobre una ruta; los contadores de `show policy <política>` indican con qué coincidieron.

# Ver también

* [Política de enrutamiento (policy-options)](/s/wiki/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — la página que reúne este tema
