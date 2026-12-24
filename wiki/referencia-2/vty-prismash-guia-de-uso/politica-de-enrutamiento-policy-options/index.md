# Política de enrutamiento (policy-options)

Referencia de todo lo que `policy-options` acepta en el `prismash`: listas de prefijos, communities, large y extended communities, expresiones de AS-path, políticas con sus terms, dónde se aplica una política y cómo verificarla antes y después: cuántas rutas coincidieron con cada term, qué haría con una ruta y qué política decidió una ruta que tiene el equipo. Para quien escribe filtros de BGP o decide qué entra en OSPF e IS-IS.

La política se escribe una sola vez, con nombre, en el formato de Junos, y se aplica en tantos lugares como sea necesario. El equipo la traduce a lo que entiende el enrutamiento en el `commit`.

# Los niveles y los prompts

`policy-options` es un nivel del modo de configuración, y dentro de él hay otros dos, uno dentro del otro:

| Nivel | Cómo se entra | Prompt | Qué se escribe allí |
|-------|---------------|--------|---------------------|
| `policy-options` | `policy-options` en `[edit]` | `prisma# [edit policy-options]` | listas, communities, as-paths y políticas |
| lista de prefijos | `prefix-list <nombre>` | `prisma# [edit policy-options / prefix-list <nombre>]` | una red por línea   |
| política | `policy-statement <nombre>` | `prisma# [edit policy-options / policy-statement <nombre>]` | los terms           |
| term  | `term <nombre>` dentro de la política | `prisma# [edit ...ptions / policy-statement <nombre> / term <nombre>]` | `from`, `set` y `then` |

Un prompt de más de 44 caracteres conserva el **final**, que es donde caerá la próxima línea; por eso el del term empieza con `...`. Entrar en un nivel con nombre ya crea lo que nombra: una lista o un term recién creado existe antes de tener nada dentro.

En cualquier nivel, `exit` sube un nivel y `top` vuelve a `[edit]`. `?` y TAB listan lo que acepta el nivel.

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list CLIENTES
prisma# [edit policy-options / prefix-list CLIENTES] 203.0.113.0/24
prisma# [edit policy-options / prefix-list CLIENTES] exit
prisma# [edit policy-options] community MARCA members 65000:100
prisma# [edit policy-options] policy-statement SAIDA
prisma# [edit policy-options / policy-statement SAIDA] term 10
```

La misma política, en la forma en que el equipo la guarda y en la que usted puede escribirla o pegarla:

```
policy-options
 prefix-list CLIENTES
  203.0.113.0/24
  exit
 community MARCA members 65000:100
 policy-statement SAIDA
  term 10
   from prefix-list CLIENTES
   set as-path-prepend 65000 65000
   then accept
   exit
  term 20
   from community MARCA
   then reject
   exit
  exit
 exit
```

# El nivel `policy-options`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `prefix-list` | `<nombre>` | crea o edita una lista de redes y entra en ella |
| `community` | `<nombre> members <asn:valor>...` | un conjunto con nombre de communities. Cada miembro es `ASN:valor`, ambos de 0 a 65535. Escribir el mismo nombre de nuevo **reemplaza** el conjunto |
| `large-community` | `<nombre> members <asn:valor:valor>...` | un conjunto con nombre de large communities (RFC 8092). Cada parte va de 0 a 4294967295. Escribir el mismo nombre de nuevo reemplaza el conjunto |
| `extended-community` | `<nombre> members rt:<asn>:<valor>\|soo:<asn>:<valor>...` | un conjunto con nombre de extended communities: route target (`rt`) y site of origin (`soo`). El primer campo es un ASN o una dirección IPv4. Con ASN de hasta 65535 el valor llega hasta 4294967295; con ASN mayor o con dirección, hasta 65535 |
| `as-path` | `<nombre> <expresión>` | una expresión regular de AS-path con nombre. Las comillas alrededor se quitan. Escribir el mismo nombre de nuevo reemplaza la expresión |
| `policy-statement` | `<nombre>` | crea o edita una política y entra en ella |
| `no`    | `<declaración>` | elimina una lista, una community, un conjunto de large o extended communities, un as-path o una política, con todo lo que tiene dentro |

Un nombre, de lista, community, as-path, política o term, tiene letras, números, `.`, `_` y `-`, empieza por letra o número y tiene hasta 32 caracteres.

En la expresión de AS-path, `_` es la regla del enrutamiento: cualquier frontera (inicio, fin, espacio o coma), no un guion bajo. Una expresión que no compila se rechaza en el momento.

## Dentro de `prefix-list <nombre>`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `<red>` | dirección/longitud | pone la red en la lista. IPv4 e IPv6 pueden estar en la misma lista. Los bits de host tienen que ser cero: `10.0.0.1/8` se rechaza |
| `no`    | `<red>`   | quita la red de la lista |


:::info
**Una red en una lista coincide solo consigo misma**, con esa longitud exacta. `203.0.113.0/24` en la lista no coincide con `203.0.113.128/25`. Para que coincidan también los más específicos, use `from route-filter` en el term, más abajo.

:::

## Dentro de `policy-statement <nombre>`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `term`  | `<nombre>` | crea o edita un term y entra en él. Los terms se evalúan **en el orden en que fueron creados**, no por el orden del nombre |
| `default-action` | `accept` o `reject` | lo que la política hace con la ruta que ningún term decidió, en lugar del comportamiento por defecto del lugar donde se aplica. Escribirlo de nuevo lo reemplaza |
| `no`    | `term <nombre>` | elimina el term completo |

# El term: `from`, `set` y `then`

Un term tiene tres partes. `from` dice con qué tiene que coincidir la ruta, `set` dice qué cambia en ella, `then` dice cómo termina la evaluación. Todas son opcionales.

## `from`: con qué tiene que coincidir la ruta

| Condición | Argumento | Coincide cuando |
|-----------|-----------|-----------------|
| `from prefix-list` | `<nombre>` | el prefijo de la ruta está en la lista, exactamente |
| `from route-filter` | `<red> exact` | el prefijo es esa red, con esa longitud |
| `from route-filter` | `<red> orlonger` | el prefijo es esa red o uno más específico dentro de ella |
| `from route-filter` | `<red> longer` | el prefijo es uno más específico dentro de ella, sin incluirla a ella |
| `from route-filter` | `<red> upto /<n>` | el prefijo está dentro de ella, desde su longitud hasta `/n`. `n` está entre la longitud de la red y 32 (o 128) |
| `from community` | `<nombre>` | la ruta lleva la community del conjunto con nombre |
| `from as-path` | `<nombre>` | el AS-path de la ruta coincide con la expresión con nombre |
| `from protocol` | `bgp`, `ospf`, `isis`, `static`, `direct` o `kernel` | la ruta vino de ese protocolo. `direct` son las redes de las propias interfaces |
| `from tag` | `<0-4294967295>` | la ruta lleva esa tag |
| `from metric` | `<0-4294967295>` | la ruta tiene esa métrica |
| `from neighbor` | `<dirección>` | la ruta vino de ese vecino BGP |
| `from family` | `inet` o `inet6` | el prefijo es IPv4 (`inet`) o IPv6 (`inet6`). Sin otra condición de prefijo, coincide con todos los prefijos de la familia |
| `from origin` | `igp`, `egp` o `incomplete` | el atributo origin de BGP |
| `from local-preference` | `<0-4294967295>` | la ruta tiene esa preferencia local |
| `from next-hop` | `<dirección>` | el siguiente salto de BGP es ese |
| `from large-community` | `<nombre>` | la ruta lleva la large community del conjunto |
| `from extended-community` | `<nombre>` | la ruta lleva la extended community del conjunto |
| `from validation-state` | `valid`, `invalid` o `unknown` | el resultado de la validación RPKI de origen. `unknown` es la ruta que ningún ROA cubre |
| `from source-vrf` | `<vrf>` o `default` | la ruta fue importada de esa VRF, o de la tabla default. Solo en una política de `vrf-import` |
| `from policy` | `<política>` | llama a otra política como subrutina: si ella rechaza, la ruta se rechaza; si acepta, el term continúa. En un term `then reject` es distinto: el term rechaza exactamente lo que la subrutina acepta, y lo que ella rechaza sigue al siguiente term (hasta la 0.148.12 este caso rechazaba todo lo que tomaban las demás condiciones del term). Un term llama a una sola política |

**Las condiciones del mismo tipo valen como "o"; las de tipos distintos, como "y".** Dos `from prefix-list` coinciden con una ruta que esté en cualquiera de las dos; un `from prefix-list` y un `from community` exigen ambas cosas. `from prefix-list` y `from route-filter` son del mismo tipo: los dos hablan del prefijo.

`from tag` y `from metric` valen por un solo valor: un segundo, en el mismo term, reemplaza al primero.

`from neighbor`, `from origin`, `from local-preference`, `from next-hop`, `from validation-state` y `from source-vrf` aceptan varios valores, que valen como "o". Cada combinación de ellos se convierte en una regla en el enrutamiento, y un term puede tener como máximo 10 combinaciones: más que eso se rechaza en el `commit`, y la salida es dividir el term en dos.

`from validation-state` solo tiene sentido con un caché RPKI configurado. Sin caché, toda ruta es `unknown`, y el `commit` lo advierte.

**Un term sin** `**from**` **coincide con cualquier ruta.** Así se escribe el "todo lo demás" al final de una política.

## `set`: qué cambia en la ruta

| Acción | Argumento | Qué hace |
|--------|-----------|----------|
| `set local-preference` | `<0-4294967295>`, `+<n>` o `-<n>` | la preferencia local de BGP, o sumada o restada a la que tiene la ruta |
| `set community` | `add <nombre>` | agrega las communities del conjunto a las que la ruta ya tiene |
| `set community` | `set <nombre>` | reemplaza las communities de la ruta por las del conjunto |
| `set community` | `delete <nombre>` | quita de la ruta las communities del conjunto |
| `set large-community` | `add`, `set` o `delete` `<nombre>` | agrega, reemplaza o quita las large communities del conjunto |
| `set extended-community` | `add` o `set` `<nombre>` | agrega o reemplaza las extended communities del conjunto. No hay `delete`: el enrutamiento no sabe quitar extended communities por lista |
| `set as-path-prepend` | `<asn>...` | antepone esos ASN, en el orden escrito |
| `set as-path-prepend` | `last-as <1-10>` | repite el primer AS del camino (el del vecino) esa cantidad de veces |
| `set as-path` | `remove-private` | quita del AS-path todo AS privado (64512 a 65534 y 4200000000 a 4294967294), dondequiera que esté, incluso el del propio vecino |
| `set metric` | `<0-4294967295>` | la métrica: el MED en BGP, el costo en OSPF e IS-IS |
| `set tag` | `<0-4294967295>` | la tag de la ruta |
| `set next-hop` | `<dirección>` | el siguiente salto en BGP, IPv4 o IPv6 |
| `set next-hop` | `self`    | en un `export`, anuncia este equipo como siguiente salto |
| `set next-hop` | `peer-address` | en un `import`, usa la dirección del vecino como siguiente salto |
| `set next-hop` | `discard` | descarta el tráfico hacia el prefijo: es el blackhole disparado remotamente (RTBH). El siguiente salto pasa a ser 192.0.2.1 (o 100::1 en IPv6), que el equipo resuelve a un blackhole. En un vecino eBGP directo, el vecino necesita `neighbor <vecino> disable-connected-check`: sin eso el enrutamiento no resuelve ese siguiente salto, la ruta no se instala y el tráfico sigue la ruta menos específica. El `commit` lo rechaza e indica la línea que falta |
| `set med` | `<0-4294967295>`, `+<n>`, `-<n>` o `igp` | el MED de BGP; `igp` usa la métrica del IGP hasta el siguiente salto |
| `set weight` | `<0-65535>` | el peso, que solo vale en este equipo y pesa antes que la preferencia local |
| `set origin` | `igp`, `egp` o `incomplete` | el atributo origin |
| `set metric-type` | `1` o `2` | el tipo de la ruta externa en OSPF. Solo en un `export` hacia OSPF o en el `default-information` de OSPF |
| `set src` | `<dirección>` | la dirección de origen que lleva la ruta instalada en Linux, para lo que el propio equipo envía por ella. Solo en una `fib-policy`. Un term con `set src` IPv4 vale solo para rutas IPv4, como si tuviera `from family inet` (y lo mismo para IPv6) |

Los `set` solo se aplican cuando el term coincide.

## `then`: cómo termina el term

| Comando | Qué hace |
|---------|----------|
| `then accept` | acepta la ruta, con los `set` del term, y **detiene** la evaluación |
| `then reject` | rechaza la ruta y detiene la evaluación |
| `then next term` | aplica los `set` y sigue al siguiente term |
| `then next policy` | aplica los `set` y pasa la ruta a la siguiente política de la cadena. En una política sola, vale el comportamiento por defecto del lugar donde se aplica |
| sin `then` | lo mismo que `then next term` |

Un term tiene un solo `then`: escribir otro reemplaza al anterior.

Cambiar la ruta es siempre `set`. A diferencia de Junos, `then` no lleva acción: `then local-preference 200` se rechaza, y la forma correcta es `set local-preference 200` con `then accept`.

## `no` dentro del term

| Comando | Qué hace |
|---------|----------|
| `no from <condición>` | quita esa condición |
| `no set <acción>` | quita esa acción |
| `no then <como>` | quita el `then`, y el term vuelve a seguir al siguiente |

El `no` lleva la declaración completa, tal como se escribió: `no from prefix-list CLIENTES`, no `no from`.

# La ruta que ningún term decidió

El comportamiento por defecto depende de dónde se usa la política, como en Junos:

| Dónde se aplica la política | Ruta que ningún term aceptó ni rechazó |
|-----------------------------|----------------------------------------|
| `import` o `export` en un vecino BGP | **aceptada**                           |
| `export` hacia OSPF o IS-IS | **no exportada**                       |
| `network ... policy`, `aggregate-address ... policy`, `table-policy` | **aceptada**: anunciada, o instalada   |
| `fib-policy`                | **instalada**                          |
| `default-originate policy`, `default-information originate ... policy` | **no cuenta**: sin un term que acepte, el default no se origina |
| `suppress-policy`           | **no suprimida**                       |
| las dos políticas de `advertise` | **fuera**: no se anuncia ni cuenta como presente |
| `vrf-import ... policy`     | **no importada**: la VRF solo recibe lo que un term aceptó |

Para rechazar el resto en BGP, use `default-action reject` en la política, o termine con un term sin `from` y con `then reject`. Para exportar el resto a un IGP, `default-action accept`, o un term sin `from` y con `then accept`.

En una cadena, la ruta que ningún term de una política decidió pasa a la siguiente; el `default-action` de una política, cuando existe, decide allí mismo.

El resto de la política de enrutamiento tiene página propia:

| Página | Qué trae |
|--------|----------|
| [policy-options: qué se rechaza](/s/wiki/doc/policy-options-que-se-rechaza-HrmZmDACf6) | los rechazos, uno por uno, y qué hacer |
| [policy-options: dónde se aplica una política y cómo comprobarla](/s/wiki/doc/policy-options-donde-se-aplica-una-politica-y-como-comprobarla-LMa6HJU2md) | los puntos de aplicación, `show policy` y `test policy` |

# Vea también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, peer groups y familias de direcciones, donde se aplican `import` y `export`
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — OSPF e IS-IS, y las route-maps y listas escritas en la forma del propio enrutamiento
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo llega la política al enrutamiento y cómo deshacer
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — `show policy` junto a los demás
