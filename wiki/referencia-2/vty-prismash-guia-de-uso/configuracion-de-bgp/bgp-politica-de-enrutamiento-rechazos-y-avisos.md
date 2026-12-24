# BGP: política de enrutamiento, rechazos y avisos

La política de enrutamiento aplicada a las sesiones BGP, lo que se rechaza antes de llegar al enrutamiento y lo que solo se avisa. Esta página forma parte de [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx).

# Política de enrutamiento: `policy-options`

La política se escribe una vez, con nombre, y se aplica en cada vecino como `import` (lo que entra) o `export` (lo que sale). El formato es el de Junos. Las listas con nombre y las políticas quedan en `policy-options`:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list OUTRO-AS
prisma# [edit policy-options / prefix-list OUTRO-AS] 198.51.100.0/24
prisma# [edit policy-options / prefix-list OUTRO-AS] exit
prisma# [edit policy-options] community NOSSA members 65000:100
prisma# [edit policy-options] policy-statement DO-TRANSITO
prisma# [edit policy-options / policy-statement DO-TRANSITO] term sem-outro-as
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] from prefix-list OUTRO-AS
prisma# [edit policy-options / policy-statement DO-TRANSITO / term sem-outro-as] then reject
```

Lo que acepta cada nivel de `policy-options`:

| Nivel | Comando | Qué hace |
|-------|---------|----------|
| `policy-options` | `prefix-list <nombre>` | crea o edita una lista de redes y entra en ella; dentro, una red por línea (`<red>/<longitud>`, sin bits de host) y `no <red>` para quitarla |
| `policy-options` | `community <nombre> members <asn:valor>...` | un conjunto de communities con nombre; escribir de nuevo el mismo nombre lo reemplaza |
| `policy-options` | `as-path <nombre> <expresión>` | una expresión regular de AS-path con nombre |
| `policy-options` | `policy-statement <nombre>` | crea o edita una política y entra en ella |
| `policy-options` | `no <declaración>` | elimina una lista, una community, un as-path o una política |
| `policy-statement` | `term <nombre>` | crea o edita un term y entra en él |
| `policy-statement` | `no term <nombre>` | elimina el term completo |
| `term` | `from ...`, `set ...`, `then ...` | las tres partes, en la tabla de abajo |
| `term` | `no <declaración>` | elimina un `from`, un `set` o el `then` |

Un nombre (de lista, community, as-path o política) tiene letras, números, `.`, `_` y `-`, hasta 32 caracteres. Un `then` nuevo reemplaza al anterior del mismo term: vale la última palabra dicha.

Cada `term` se evalúa en el orden en que se escribió, y tiene tres partes:

| Parte | Qué dice |
|-------|----------|
| `from` | lo que la ruta debe cumplir: `prefix-list <nombre>`, `route-filter <red> exact\|orlonger\|longer\|upto /<n>`, `community <nombre>`, `as-path <nombre>`, `protocol bgp\|ospf\|isis\|static\|direct\|kernel`, `tag <n>`, `metric <n>`. Varias del mismo tipo valen como "o"; de tipos diferentes, como "y". Sin `from`, el term coincide con todo |
| `set` | lo que cambia en la ruta: `local-preference <n>`, `community add\|set\|delete <nombre>`, `as-path-prepend <asn>...`, `metric <n>`, `tag <n>`, `next-hop <dirección>` |
| `then` | cómo termina el term: `accept` o `reject` detienen la evaluación; `next term`, o ningún `then`, aplica los `set` y sigue al próximo term; `next policy` pasa la ruta a la próxima política de una cadena |

**Una ruta que ningún term decidió se acepta**, en el `import` y en el `export`, como en Junos. Para rechazar el resto, use `default-action reject` en la política, o termine con un term sin `from` y con `then reject`.

Las tablas de arriba son el resumen. Todas las condiciones y acciones, las cadenas de políticas, el `default-action` y los otros lugares donde se aplica una política están en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).

La política se aplica dentro de la familia de direcciones de BGP, por vecino o peer group:

```
router bgp 65000
 address-family ipv4 unicast
  neighbor 10.0.0.2 import DO-TRANSITO
  neighbor 10.0.0.2 export PARA-O-TRANSITO
 exit-address-family
```

El equipo traduce cada política aplicada a lo que entiende el enrutamiento. En la configuración vigente, el vecino aparece con `route-map PO-DO-TRANSITO-IN in`. Los nombres que empiezan con `PO-` son de esa traducción: una `route-map` o una `prefix-list` escrita a mano con ese comienzo se rechaza.

Medido en un laboratorio con dos enlaces al mismo tránsito y un tercer AS detrás de él:

* el `import` con `then reject` quitó del enlace el prefijo del otro AS;
* `set local-preference 200` en un enlace lo convirtió en el camino elegido, y el dataplane pasó a reenviar solo por él;
* el `export` con `as-path-prepend` y `community add` llegó así al vecino;
* sin las líneas de `import` y `export`, nada de eso sucedió.

## Verificar una política: `show policy` y `test policy`

`show policy` lista las políticas, cuántos terms tiene cada una y dónde las aplica el enrutamiento vigente. Con el nombre, muestra los terms tal como se escribieron:

```
prisma> show policy
policy-statement UP
  terms: 2
  applied: neighbor 10.0.0.2 import, ospf export
```

`test policy <política> <prefijo>` muestra lo que hace la política con una ruta hacia ese prefijo, term por term, antes de que usted la aplique en cualquier lugar:

```
prisma> test policy UP 198.51.100.0/23
  term 10: no match
      the prefix is in none of its lists or filters
  term 20: reject
      matches
result: reject, by term 20
```

La prueba parte solo del prefijo. Una condición que el prefijo por sí solo no responde (community, as-path, protocolo, tag, métrica) no se adivina: el term aparece como "decide, si la ruta tiene eso", y la prueba sigue como si no lo tuviera, para que usted vea los dos caminos. Cuando ningún term decide, la respuesta indica los dos valores predeterminados: aceptado en un vecino BGP, no exportado a OSPF o IS-IS.

En modo de configuración, `show policy` mira la candidata, es decir, lo que usted está escribiendo y todavía no aplicó. `test policy` existe solo en el modo operacional y prueba la política vigente: para probar un cambio, haga el `commit` y pruebe a continuación, o lea la candidata con `show policy`.

## Exportar a OSPF e IS-IS

La misma política exporta rutas hacia OSPF o IS-IS. Dentro de `router ospf` o de `router isis`, `export <política>` redistribuye lo que ella acepta, y solo eso:

```
prisma# [edit] policy-options
prisma# [edit policy-options] prefix-list LOOPBACKS
prisma# [edit policy-options / prefix-list LOOPBACKS] 10.255.0.0/16
prisma# [edit policy-options / prefix-list LOOPBACKS] exit
prisma# [edit policy-options] policy-statement PARA-O-OSPF
prisma# [edit policy-options / policy-statement PARA-O-OSPF] term estaticas
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] from protocol static
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] set metric 77
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] then accept
prisma# [edit policy-options / policy-statement PARA-O-OSPF / term estaticas] top
prisma# [edit] router ospf
prisma# [edit router ospf] export PARA-O-OSPF
```

**En una exportación a OSPF o IS-IS, una ruta que ningún term aceptó no se exporta**, como en Junos. Es lo contrario de BGP, donde lo que nadie decidió pasa: aquí, solo entra en el protocolo lo que la política aceptó a propósito. `from protocol` indica de dónde vino la ruta: `static`, `direct` (las redes de las interfaces), `kernel`, `bgp`, o el otro protocolo interno; un term sin `from protocol` vale para cualquier origen.

`no export <política>` lo deshace. En IS-IS la exportación vale para IPv4 e IPv6 y para los dos niveles.

**Lo que solo existe en una ruta BGP se rechaza en una exportación a OSPF o IS-IS:** `from community`, `from as-path`, `set local-preference`, `set community`, `set as-path-prepend` y `set next-hop`. Un mapa que ignorara en silencio la condición de un term exportaría justamente lo que ese term se escribió para retener.

Medido en un laboratorio con una adyacencia OSPF y dos rutas estáticas: la política que aceptaba solo una de ellas, con `set metric 77`, hizo que el vecino recibiera esa ruta con costo 77, y solo esa. Con `redistribute static` en lugar de la política, llegaron las dos, con el costo predeterminado.

## Route-maps y listas, la forma del propio enrutamiento

`policy-options` es la forma recomendada, pero no la única: las route-maps y las listas del enrutamiento siguen aceptándose, y son lo que usa un vecino en `neighbor <vecino> route-map <nombre> in|out` y `neighbor <vecino> prefix-list <nombre> in|out`. Lo que `prismash` verifica de ellas, escrito en el nivel superior del modo de configuración:

| Comando | Qué crea |
|---------|----------|
| `ip prefix-list <nombre> ...` e `ipv6 prefix-list <nombre> ...` | una lista de prefijos, con `permit`/`deny` y rango `ge`/`le` |
| `bgp as-path access-list <nombre> ...` | una lista de expresiones de AS-path |
| `bgp community-list <nombre> ...` y `bgp large-community-list <nombre> ...` | una lista de communities o de large communities |
| `route-map <nombre> permit\|deny <seq>` | una cláusula de route-map; entra en ella |

Dentro de una cláusula de route-map:

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `match ip address prefix-list` | `<lista>` | rutas IPv4 cuyo prefijo está en la lista |
| `match ip next-hop prefix-list` | `<lista>` | rutas IPv4 cuyo próximo salto está en la lista |
| `match ipv6 address prefix-list` | `<lista>` | rutas IPv6 cuyo prefijo está en la lista |
| `match rpki` | `valid`, `invalid` o `notfound` | según el estado de la validación de origen (sección RPKI, abajo) |
| `match as-path` | `<lista>` | según el AS-path |
| `match community` y `match large-community` | `<lista>` | según las communities |
| `match metric` | `<0-4294967295>` | según el MED |
| `match peer` | `<vecino>` | según el vecino que envió la ruta |
| `set local-preference` | `<0-4294967295>` | qué camino prefiere este equipo; gana el mayor |
| `set metric` | `<valor>`, `+`/`-` valor, `rtt`, `+rtt`, `-rtt`, `igp` o `aigp` | el MED enviado, reemplazado o ajustado |
| `set community` y `set large-community` | `<AS:NN> [additive]` | las communities transportadas; `additive` mantiene las que ya estaban |
| `set next-hop` | `<A.B.C.D>` | el próximo salto anunciado |
| `set as-path prepend` y `set as-path exclude` | `<asn> [<asn> ...]` | alarga el camino, o le quita AS |
| `set weight` | `<0-4294967295>` | la preferencia local de este equipo, nunca anunciada |
| `set origin` | `igp`, `egp` o `incomplete` | el atributo de origen |
| `call`  | `<route-map>` | ejecuta otra route-map antes de decidir |
| `on-match next` u `on-match goto <seq>` |           | qué hacer cuando la cláusula coincide |
| `description` | `<texto>` | para qué sirve la cláusula |

Lo que no está en estas tablas también llega al enrutamiento, marcado con `<- not checked`. Los detalles (el orden de las cláusulas, lo que se rechaza, el rango `ge`/`le`, las expresiones de AS-path) están en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# Lo que se rechaza antes de llegar al enrutamiento

Son rechazos de **forma**, no de funcionamiento: si el vecino va a responder no está en la configuración, y el equipo no finge saberlo.

* **vecino sin** `**remote-as**`: FRR rechaza cualquier otra sentencia suya; en una sesión sin dirección FRR la acepta y deja el vecino detenido en Idle con AS 0 para siempre, lo que es peor, así que el rechazo vale para las dos formas;
* **sesión sin dirección apuntada a una interfaz que el equipo no tiene**: FRR la acepta, el vecino queda en Idle y no se dice nada más sobre él;
* **peer group que nadie declaró**: `neighbor X peer-group IX` sin el `neighbor IX peer-group` que crea el grupo;
* **miembro cuyo grupo tampoco tiene AS**: el miembro hereda el AS del grupo, así que un vecino sin AS propio está correcto cuando el grupo tiene uno; lo que no puede pasar es que ninguno de los dos lo tenga;
* `**update-source**` **apuntando a una interfaz que el equipo no tiene**: FRR lo acepta, la sesión sale de ningún lugar y nunca levanta, y la configuración sigue viéndose bien.

## Una route-map citada y nunca definida

```
error: no route-map called 'RM-TRANSITO-IN' is defined, and FRR denies
    everything this statement governs until one is; define it, or write
    'route-map RM-TRANSITO-IN permit 10' to let everything through
    neighbor 200.150.0.2 route-map RM-TRANSITO-IN in
```

Este es el rechazo que evita la sesión silenciosa. El enrutamiento **acepta** apuntar un vecino a una route-map que no existe: la sesión levanta, queda Established, y no transporta ninguna ruta. Tres semanas después `show bgp summary` muestra una sesión activa con cero prefijos, y la configuración sigue viéndose perfectamente bien: la política está allí, escrita, apuntando a la nada.

El rechazo vale para las tres formas que se midieron negando todo: `neighbor <dirección> route-map`, `redistribute ... route-map` y `network <prefijo> route-map`. El mensaje **nombra la route-map que falta** e indica las dos salidas: definir la política, o escribir la cláusula que deja pasar todo.


:::info
`call` a una route-map inexistente **no** se rechaza, y la diferencia se midió, no se dedujo: el enrutamiento salta una llamada que no se resuelve y la cláusula sigue adelante, así que el prefijo se sigue anunciando. Es una línea muerta, no una línea peligrosa:

```
warning: no route-map called 'RM-COMUNIDADES' is defined; FRR skips a call it
    cannot resolve, so this line does nothing
    call RM-COMUNIDADES
```

Lo contrario (una route-map definida que nadie usa) también es solo una advertencia. La configuración muerta es desorden, no peligro, y es exactamente lo que queda en el equipo entre dos commits de quien arma la política empezando por la política.

:::


:::info
En un equipo que **ya está** en ese estado la sentencia sale como advertencia y el commit pasa. Es a propósito: la misma verificación se ejecuta cuando el equipo carga la configuración guardada en el arranque, y allí rechazaría el archivo **completo**: un equipo cuya configuración guardada tiene la referencia arrancaría sin nada. Se rechaza el commit que **introduce** la referencia; el equipo que ya la tiene sigue pudiendo trabajarse.

:::

# Lo que se advierte y no se rechaza

## Una sesión eBGP sin `maximum-prefix`

```
warning: this eBGP session has no 'maximum-prefix': a peer that leaks a full
    table fills this box and nothing here stops it. 'neighbor 200.150.0.2
    maximum-prefix 10000' tears the session down instead of the box
    neighbor 200.150.0.2 remote-as 65001
```

Un vecino que filtra la tabla completa dentro de un equipo dimensionado para algunos miles de rutas tira el equipo, y BGP **no impide nada por defecto**: el enrutamiento acepta cada prefijo que envíe el vecino hasta que se acaba la memoria. `maximum-prefix` es la única sentencia que tira la sesión en lugar del equipo, y hasta ahora nada en este equipo mencionaba que faltaba.

Es **advertencia y nunca rechazo**, y es la decisión correcta: un route server, un cliente cuya tabla se sabe pequeña y un enlace de laboratorio funcionan sin límite a propósito. La elección es de quien opera.


:::info
La advertencia **habla una vez**: sale por los vecinos que **este cambio** pone en ese estado. Un equipo con tres tránsitos deliberadamente sin límite cargaría tres advertencias en cada commit que hiciera por el resto de su vida, y una alarma que siempre está encendida es una alarma que nadie lee.

Las sesiones **iBGP** quedan fuera por decisión, no por olvido: del otro lado hay un equipo del mismo operador, la tabla es la que este AS ya decidió cargar, y un límite allí se dispara cuando la red crece y no cuando alguien filtra. Vale para `remote-as` igual al AS de la propia estrofa y para `remote-as internal`.

Un `maximum-prefix` en el **peer group** cubre a todos sus miembros: es donde quien tiene seis tránsitos pone el límite una sola vez. En cambio `maximum-prefix-out` no lo cubre: esa sentencia limita lo que **este** equipo anuncia, que es otro asunto.

:::

# Ver también

* [Configuración de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx) — la página que reúne este tema
