# Comandos show

Qué responde cada `show` del `prismash`, cómo filtrar la salida y cómo leer las pantallas que más importan en una investigación. Para quien opera el equipo y necesita saber qué comando responde la pregunta que tiene entre manos.

Los comandos `show` funcionan en los modos operacional **y** de configuración, en cualquier nivel.

## `show cgnat`

Los cuatro primeros responden la pregunta de un operador en lugar de informar un contador. Todos sacan la respuesta del **dataplane**, y todos se responden aquí: un operador que tuviera que bajar a la línea de comandos del dataplane para diagnosticar sería un operador para quien esta VTY es decoración.

| Comando | Argumento | Responde |
|---------|-----------|----------|
| `show cgnat subscriber` | `<dirección-interna>` | todo sobre un suscriptor |
| `show cgnat translation` | `<dirección-pública> <puerto> [at <tiempo>]` | quién estaba detrás de una dirección pública y puerto; con `at`, en un instante pasado |
| `show cgnat top` | `[<n>]`   | suscriptores más cerca de agotar sus bloques |
| `show cgnat drops` |           | por qué no pasaron los paquetes |
| `show cgnat pool` | `[<pool>]` | pools configurados, la capacidad de cada uno y la distribución de cuánto usan los suscriptores de su propio bloque; con el nombre, un solo pool, más lo que traduce y hacia dónde, y de qué prefix-list vino cada lado |
| `show cgnat session` |           | sesiones activas por thread |
| `show cgnat memory` |           | la memoria del CGNAT: cuánto tiene el heap, cuánto está en uso, cuántas sesiones caben todavía y el valor asignado |
| `show cgnat blocks` |           | bloques asignados en `mode bpa`, y cuántos retiene un reenvío de puertos |
| `show cgnat logging` |           | estado de la exportación de los eventos de bloque: UDP, TCP y syslog |
| `show cgnat identity` |           | cuántas identidades de suscriptor tiene el equipo y cuándo las leyó — nunca una identidad en sí |
| `show cgnat history` |           | trail fechado de configuración |
| `show cgnat history verify` |           | verifica el encadenamiento de hashes del trail y nombra la primera entrada que no coincide |
| `show cgnat alg` |           | qué ALG tiene activados el dataplane, por pool |
| `show cgnat forward` | `[<pool>]` | los reenvíos de puertos que tiene el dataplane |
| `show cgnat ha` | `[peer <archivo>]` | si este equipo y el par mapean a los suscriptores de la misma forma; sin `peer`, compara con la copia de la configuración del par guardada en el equipo |

`show cgnat translation` es el comando que responde una orden judicial: dada una IP pública, un puerto y un instante, quién era el suscriptor.

`at <tiempo>` pide la respuesta para un instante pasado, escrito como el `since` de `show log` (`2026-10-05T14:00`, o `2h` hacia atrás desde ahora). Solo vale donde la respuesta es la fórmula — un pool determinístico, fuera de la reserva —, porque la fórmula vale para cualquier instante; para un bloque BPA o de la reserva el equipo rechaza el `at` y dice dónde está el pasado: el log de bloques da la dirección interna, y `show pppoe history address <a> at <tiempo>` la sesión. En un equipo con PPPoE, la respuesta trae debajo la sesión PPPoE que tenía esa dirección interna, ahora o en el instante pedido.

`show cgnat` responde por el dataplane completo, NAT44 y NAT64 juntos. Para las preguntas solo de NAT64 están `show nat64 pool`, `show nat64 subscriber <dirección-IPv6>` y `show nat64 translation <dirección-pública> <puerto>`: cada una rechaza lo que no es NAT64 y dice qué `show cgnat` responde.

`show cgnat history` es el otro lado de eso en el modo determinístico — qué configuración estaba vigente en esa fecha, y quién la puso ahí. `show cgnat history verify` es lo que prueba que ese trail no fue alterado después: es la verificación que hay que ejecutar antes de entregar una respuesta, y antes de borrar el disco de un equipo.

### `show cgnat alg` y `show cgnat forward`: lo que tiene el dataplane, no lo que dice el archivo

Los dos responden una pregunta diferente de la que responde `show configuration`. El archivo dice lo que se pidió; estos dicen lo que está haciendo el equipo, y las dos cosas se separan en silencio.

```
prisma> show cgnat alg
provider-a
  ftp    on   FTP PORT/EPRT and the 227/229 replies
  rtsp   off  RTSP Transport client_port, and the media pair it needs
  pptp   on   PPTP control channel and its GRE data channel
  esp    on   IPsec ESP passthrough, bound to the peer gateway
  sip    on   SIP over UDP: Via, Contact, SDP, and the RTP pair it needs
```

Son los **cinco** ALG del producto, uno por línea, con la descripción que imprime el equipo en inglés. Es la pantalla para "las transferencias FTP de este cliente se cuelgan": dice si el ALG está activado **en el dataplane**, que no es la misma pregunta que si está en el archivo.

```
prisma> show cgnat forward
pool provider-a
  tcp 200.150.0.17:8080 -> 100.64.0.5:80
```

Y esto es lo primero que hay que establecer cuando alguien llama diciendo que el reenvío de puertos no funciona: si el equipo tiene el reenvío. Acepta el nombre de un pool para filtrar: `show cgnat forward provider-a`.

## `show route` — la tabla que reenvía

| Comando | Muestra |
|---------|---------|
| `show route` | la tabla de reenvío del VPP: lo que este equipo realmente hace con un paquete |
| `show route verbose` | la FIB del VPP y la RIB del FRR lado a lado, **marcando dónde discrepan** |
| `show route <prefijo>` | lo mismo, para un destino |

```
prisma> show route
  Destination    Next hop    Interface Kind
  0.0.0.0/0      200.150.0.1 enp2s0    forward
  200.150.0.0/24 -           enp2s0    connected

  2 entries carrying traffic
```


:::warning
`show ip route` responde por la tabla del **FRR**, no por la que reenvía. En un equipo que está descartando el tráfico, la ruta aparece presente y correcta ahí.

Cuando el tráfico no pasa y la ruta parece correcta, `show route verbose` es el comando: compara las dos tablas y dice qué prefijo está en una y no en la otra.

:::

Los comandos `show` más largos tienen página propia:

| Página | Qué trae |
|--------|----------|
| [show interface: las interfaces del dataplane](/s/wiki/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) | los puertos, los contadores, el MTU, las VRF y el rol de cada interfaz |
| [show hardware y show version: las placas y las versiones](/s/wiki/doc/show-hardware-y-show-version-las-placas-y-las-versiones-EgnpSqZL6g) | las placas, lo que reconoce el kernel, las versiones y los daemons activos |
| [Los demás comandos show](/s/wiki/doc/los-demas-comandos-show-Vs3dMwFlWy) | el resto de los `show` del modo operativo |
| [show log: qué pasó en el equipo](/s/wiki/doc/show-log-que-paso-en-el-equipo-Q8eKCE3ces) | el registro de eventos, los tipos y cómo filtrar |

## `show this` — qué hay en la jerarquía en la que estoy

Dentro de un bloque de configuración, muestra lo que tiene ese bloque y nada por encima de él:

```
prisma# [edit nat / cgnat / pool residential] show this
pool residential
 prefix-inside 100.64.0.0/22
 prefix-outside 200.150.0.16/30
 block-size 512
 policy interleaved
 mode deterministic
 tcp-mss 1400
 exit
```

Muestra la **candidata**, no la configuración vigente: quien está en medio de una edición pregunta sobre lo que está construyendo.

Observe que `policy` y `mode` aparecen sin que usted los haya escrito. No es la pantalla agregando nada: son los tres campos que todo pool tiene por construcción — `block-size`, `policy` y `mode` —, y un pool sin ellos no existe. Si la pantalla los omitiera cuando están en el valor por defecto, dejaría de decir lo que el pool está haciendo mientras el pool sigue haciéndolo. Es la misma razón por la que `no policy` se rechaza.

Dentro de un pool, el bloque sale como se escribe ahí: `pool residential` y los campos. En `cgnat`, `show this` muestra lo que tiene el nivel; en `nat`, el bloque entero; en `system` y en los niveles debajo de él, lo que tiene ese nivel. `show configuration` y `show running-config`, que muestran el equipo entero, traen el CGNAT como el bloque `nat` > `cgnat` — pools y ajustes globales, en el orden en que se escribe —, el lado de CGNAT de cada interfaz (`cgnat inside` o `cgnat outside`) dentro del bloque de la propia interfaz, y las rutas estáticas en un bloque `router static`. Es también como graba el `save`, así que copiar la pantalla a un archivo y cargarlo de vuelta funciona.

El prompt nombra dónde está usted, incluso qué pool o qué interfaz — `[edit interface enp2s0]` — para que la próxima declaración no caiga en el bloque equivocado.

## Lo que el equipo verificó, y lo que solo pasó de largo

El `prismash` conoce parte de las sentencias de enrutamiento y pasa el resto al enrutamiento sin leerlo. Las dos cosas aparecían iguales en la pantalla. Ahora no:

```
prisma# [edit] show configuration
...
! routing
router bgp 65000
neighbor 10.0.0.2 remote-as 65001
coalesce-time 1000  <- not checked
neighbor 10.0.0.2 soft-reconfiguration inbound  <- not checked
exit
! prismash: 2 statement(s) above are marked '<- not checked': this VTY has no
! prismash: grammar for them and handed them to FRR word for word
```

La marca `<- not checked` quiere decir: **este equipo no tiene gramática para esta línea y la entregó al enrutamiento exactamente como se escribió.** No quiere decir que la línea esté mal - mucha configuración correcta de FRR pasa por aquí. Quiere decir que quien la verificó fue el enrutamiento, en el `commit`, y no el `prismash`, en el prompt.

Lo que decide la marca es la misma lista que ofrece el `?` en ese bloque. Por eso la **misma** sentencia puede salir marcada en un lugar y no en otro: `soft-reconfiguration inbound` se conoce dentro de `address-family` y no se conoce directamente dentro de `router bgp`.

La marca aparece en `show configuration`, `show running-config` y `show this`. La más útil es la del `show this`, porque es la que aparece **mientras usted todavía está escribiendo**, y no después.

En un bloque que el equipo no modela de ninguna forma, la marca viene ya en el encabezado - la noticia ahí es que no se leyó nada de ese bloque:

```
prisma# [edit vrf red] show this
vrf red  <- not checked
 ip route 10.9.0.0/16 10.0.0.9  <- not checked
```

La marca es **solo de pantalla**. No entra en el archivo que graba el `save`, no va al enrutamiento en el `commit` y no aparece en las revisiones de rollback: el archivo que el equipo lee en el arranque tiene que ser un archivo que el enrutamiento acepte. Copiar la pantalla marcada a un archivo y cargarla de vuelta funciona - el equipo quita la marca y la línea final en la lectura.

La línea final solo aparece cuando hay algo marcado. Una advertencia que aparece siempre es una advertencia que nadie lee.

## `show bgp summary`, `show ospf` y `show isis` — la adyacencia, y lo que de ella llegó a reenviar

Son cinco comandos — `show bgp summary`, `show ospf neighbor`, `show ospf interface`, `show isis adjacency` y `show isis interface` — y lo que agregan a lo que el enrutamiento ya responde es la **última línea**: cuántos prefijos de ese protocolo están en la tabla que de hecho reenvía. Una ruta que el enrutamiento tiene y el dataplane nunca recibió es invisible en cualquier comando que responda por el enrutamiento, y las dos mitades parecen sanas miradas por separado.

`show bgp summary` trae una línea por sesión — vecino, AS, estado, prefijos recibidos y hace cuánto tiempo está arriba —, después el conteo de sesiones establecidas y luego la misma última línea sobre la tabla que reenvía. El resto de `show bgp` se pasa al enrutamiento sin cambios.

```
prisma> show ospf neighbor
  Neighbour         Interface      State            Dead       Up
  10.0.0.2          vppwan0        Full/DR          38         00:12:41

  1 adjacency(ies), 1 full
  all 3 OSPF prefix(es) are in the forwarding table
```

Cuando alguno no llegó, la línea dice **cuántos** y nombra hasta cinco:

```
  2 of 7 OSPF prefix(es) are NOT in the forwarding table
    10.20.0.0/24
    10.20.1.0/24
    'show route verbose' compares the two tables in full
```

### La adyacencia que se detiene en Exchange

`show ospf neighbor` es donde el equipo dice algo que el enrutamiento no dice: una adyacencia que no sale de `Exchange` casi siempre es MTU. OSPF lleva la MTU de la interfaz dentro de los paquetes de descripción de la base, y quien los recibe descarta los que anuncian una MTU mayor que la suya **sin registrar nada, en los dos lados**. Es la falla que cuesta una tarde en lugar de un minuto.

El equipo no tiene forma de saber la MTU del otro lado, pero sabe lo que **él** está anunciando - y ese es el número que hay que comparar. En este equipo quien anuncia es la interfaz del lado del sistema, que empieza en la MTU de la interfaz del dataplane — 1500 desde la 0.152.1, 9000 en un equipo instalado antes —, así que verifique los dos lados antes que nada.

### `show ospf interface` y `show isis interface`

Lo que cada protocolo cree sobre cada interfaz, al lado de lo que tiene el dataplane. En IS-IS esa pantalla responde una pregunta específica: un circuito `Up` con **cero** vecinos, y por qué.

```
prisma> show isis interface
  Interface      Area       Circuit   State      Level   Metric   Neighbours
  vppwan0        CORE       0x1       Up         L2      10       0
```

Cero vecinos en un circuito que está `Up` es el síntoma de que IS-IS no se está entregando al sistema: las tramas de IS-IS no viajan sobre IP, viajan directamente sobre el enlace, y tienen que entregarse explícitamente. Sin eso el equipo arranca, commitea limpio, el proceso de IS-IS sube, la configuración se lee de vuelta correcta **y la adyacencia nunca se forma**. La pantalla lo dice en lugar de dejar al operador con un contador.

`show isis adjacency` es la misma lectura por vecino, con la misma última línea sobre la tabla que reenvía.

## Filtrar la salida con `|`

Cualquier `show` acepta filtros después de una barra vertical, y pueden encadenarse:

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

| Filtro | Qué hace |
|--------|----------|
| `include <texto>` | mantiene las líneas que contienen el texto |
| `match <texto>` | lo mismo que `include`, para quien escribe así |
| `exclude <texto>` | descarta las líneas que contienen el texto |
| `section <texto>` | mantiene el bloque que abre la línea que coincide, hasta la próxima línea que empieza en la columna 0 |
| `count` | cuántas líneas, en lugar de las líneas |
| `first <n>` | las primeras n líneas |
| `last <n>` | las últimas n líneas |
| `no-more` | todo de una vez, sin detenerse en el `--More--` |

El argumento puede tener espacios: `include mode deterministic` busca esas dos palabras juntas. Un par de comillas **alrededor del argumento entero** se quita antes de la búsqueda — `section "interface Gi"` busca `interface Gi` —, porque así se escribe un pipe en cualquier shell y nadie lo escribiría de otra forma. Una comilla en medio del texto sigue siendo un carácter buscado.

Un filtro que el equipo no conoce se **rechaza**, con la lista de lo que existe — no se ignora. Ignorarlo respondería la pregunta que nadie hizo, sin nada en la pantalla que diga que eso fue lo que pasó. `first` y `last` sin número, o con algo que no es un número, también se rechazan (`needs a number, not 'x'`).

## Salida mayor que la pantalla: `--More--`

En una sesión interactiva, un `show` cuya salida supera la altura de la pantalla se detiene en el `--More--`, con la línea `--More-- (space: next page, enter: next line, q: stop)`. La paginación es automática: no existe un filtro `| more` para pedirla, y escribirlo se rechaza como cualquier filtro que el equipo no conoce.

| Tecla | Qué hace |
|-------|----------|
| espacio (o cualquier otra tecla) | la siguiente pantalla |
| Enter | la siguiente línea |
| `q` o Ctrl-C | se detiene aquí; el resto no se muestra y la sesión continúa |

`| no-more` desactiva la paginación para un comando: `show running-config | no-more`. Los filtros siguen valiendo y la paginación vale para lo que queda de ellos, así que `show running-config | include interface` solo se detiene si el resultado filtrado no cabe.

**No pagina**: `prismash -c`, `ssh <cuenta>@<equipo> "<comando>"` y cualquier salida que no va a un terminal. Un script nunca se queda esperando una tecla.

El paginador es de la propia VTY, y no el `more` o el `less` del sistema. Los dos tienen un atajo para abrir un shell (`!comando`), y entregarle la salida a uno de ellos daría un shell a una cuenta de solo lectura, que es justamente lo que el equipo no da.

`section` sirve a la forma de esta configuración: un bloque es una línea en la columna 0 más todo lo que está indentado debajo de ella. Es como se pide la configuración de una interfaz, o de un pool, sin leer el equipo entero.


:::info
**El filtro se ejecuta sobre el texto que el comando ya produjo, después de los ocultamientos.** Eso es lo que hace que `show running-config | include password` sea seguro: lo que ve el filtro es `<set, not shown>`, la misma línea que usted vería sin ningún filtro. Ningún filtro alcanza el valor que hay detrás.

La barra vertical solo es filtro después de un `show`. En una declaración de configuración es un carácter de expresión regular o de descripción — una lista de AS-path está llena de ellas — y tratarla como filtro cortaría una política en silencio.

:::

## Qué mirar primero

| Síntoma | Comando |
|---------|---------|
| "suscriptor sin internet" | `show cgnat subscriber <ip-interna>` |
| "paquetes que desaparecen" | `show cgnat drops` |
| "la ruta está ahí y el tráfico no pasa" | `show route verbose` |
| "¿de quién era esta IP:puerto?" | `show cgnat translation <ip> <puerto>` |
| "¿se va a llenar el pool?" | `show cgnat top` |
| "¿el colector está recibiendo?" | `show cgnat logging` |
| "¿qué cambió aquí?" | `show cgnat history` |
| "¿qué estoy a punto de aplicar?" | `show configuration compare` |
| "¿este puerto se cayó o alguien hizo shutdown?" | `show interface terse` |
| "¿para qué sirve este puerto?" | `show interface description` |
| "el dataplane no tiene ninguna interfaz" | `show hardware` |
| "¿el enlace está lleno?" | `show interface utilization <nombre>` |
| "¿cuánta luz está llegando? ¿errores de CRC?" | `show interface <nombre> transceiver` |
| "¿se cayó la sesión BFD?" | `show bfd peers` |
| "¿qué pasó en este equipo?" | `show log` |

## Cómo leer la respuesta de `show cgnat translation`

Este es el comando que responde una orden judicial, y su respuesta **dice cuánto vale como prueba**. No son lo mismo:

```mermaid
flowchart TD
    T["show cgnat translation<br/>&lt;ip-pública&gt; &lt;puerto&gt;"] --> Q{"La respuesta trae…"}
    Q -->|"FORMULA<br/>past or present"| A["Determinístico.<br/>El cálculo es estable, por lo tanto vale<br/>para un instante pasado —<br/>junto con show cgnat history."]
    Q -->|"BPA o DETERMINISTIC RESERVE<br/>NOW ONLY"| B["BPA, o bloque de la reserva.<br/>Describe el AHORA.<br/>El pasado está en los registros<br/>IPFIX que fueron al colector."]
```

Una respuesta de bloque BPA o de la reserva **nunca** afirma `FORMULA`. Ese rechazo es deliberado: tratar una asignación bajo demanda como si fuera aritmética estable sería presentar como prueba algo que no sostiene la afirmación.

## Qué trae cada respuesta

| Comando | En la respuesta usted encuentra |
|---------|---------------------------------|
| `show cgnat subscriber <ip>` | la dirección pública, el rango de puertos y `sessions N` |
| `show cgnat subscriber` de una IP fuera de los pools | `not inside any configured pool` — es una respuesta, no un error |
| `show cgnat translation` | el suscriptor, más `FORMULA`/`past or present`, o `BPA` (o `DETERMINISTIC RESERVE`)/`NOW ONLY` |
| `show cgnat top` | los suscriptores más cargados, con los puertos que tienen (ej.: `3/512`) |
| `show cgnat drops` | sección *packets that did not get through* con el motivo, por ejemplo `no pool for source address` |


:::info
`**show cgnat drops**` **no mezcla éxito con falla.** Los paquetes traducidos aparecen bajo su propio encabezado, fuera de la sección de descartes. El VPP cuenta las dos cosas como si fueran iguales; durante un incidente no lo son.

:::

# Ver también

* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — estos comandos aplicados a un problema real
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — lo que responde por el pasado
