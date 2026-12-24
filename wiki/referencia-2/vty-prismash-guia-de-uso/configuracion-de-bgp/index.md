# Configuración de BGP

Cómo configurar sesiones BGP con `prismash`: vecinos, peer groups, familias de direcciones y lo que el equipo rechaza antes de enviarlo al enrutamiento. Para quien está levantando un tránsito, un peering o anunciando los prefijos públicos del CGNAT.

Se entra en BGP desde el modo de configuración:

```
prisma> configure
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000]
```

`?` o TAB listan lo que vale allí dentro. Dentro de una familia de direcciones, listan otro conjunto: son gramáticas diferentes, porque la misma palabra significa cosas diferentes en los dos lugares.

# Una sesión de principio a fin

```
router bgp 65000
 bgp router-id 10.0.0.1
 neighbor 200.150.0.2 remote-as 65001
 neighbor 200.150.0.2 description transito-primario
 address-family ipv4 unicast
  neighbor 200.150.0.2 activate
  network 200.150.8.0/22
 exit-address-family
 exit
```

`remote-as` es lo que crea la sesión: sin él FRR rechaza cualquier otra sentencia de ese vecino, y el equipo la rechaza antes, indicando qué vecino falta.

`activate` es lo que hace que la sesión **transporte** esa familia. Una sesión que levanta y no transporta nada es una sesión Established y muda.

# Lo que entiende el bloque `router bgp`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `bgp router-id` | `<A.B.C.D>` | el identificador de este equipo en BGP |
| `bgp log-neighbor-changes` |           | registra todo cambio de estado de sesión |
| `bgp graceful-shutdown` |           | drena el tráfico antes de un mantenimiento (RFC 8326; sección propia más abajo) |
| `bgp default ipv4-unicast` |           | activa IPv4 unicast en todo vecino sin necesidad de `activate` |
| `bgp bestpath as-path multipath-relax` |           | trata como iguales caminos de la misma longitud que vienen de AS diferentes |
| `neighbor <vecino> ...` |           | una sesión; la tabla siguiente |
| `address-family ipv4 unicast` o `ipv6 unicast` |           | entra en la familia de direcciones; se sale con `exit-address-family` o `exit` |
| `network` | `<prefijo> [policy <política>]` | un prefijo que origina este equipo; solo se anuncia si está en la tabla de rutas |
| `aggregate-address` | `<prefijo> [summary-only] [policy <política>] [suppress-policy <política>]` | una ruta que resume las más específicas que cubre |
| `table-policy` | `<política>` | cuáles de las mejores rutas de BGP van a la tabla de reenvío |
| `redistribute` | `connected`, `static`, `ospf` o `isis` | inyecta en BGP rutas de otro origen |

En el nivel de `address-family` valen `neighbor` (la lista por familia, abajo), `network`, `aggregate-address`, `table-policy`, `vrf-import`, `redistribute` y las salidas `exit-address-family` y `exit`. Las formas con política, y el `vrf-import` entre VRFs, están en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).

# Lo que entiende un vecino

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `remote-as` | `<1-4294967295>`, `internal` o `external` | el AS del otro lado; esto es lo que crea la sesión. `internal` es su propio AS, `external` cualquier otro |
| `description` | `<texto>` | para qué sirve la sesión, para quien la lea después |
| `password` | `<texto>` | contraseña MD5 de la sesión; nunca se vuelve a imprimir |
| `update-source` | `<dirección>` o `<interfaz>` | desde dónde sale la sesión |
| `ebgp-multihop` | `<1-255>` | saltos hasta un vecino que no está en una red conectada |
| `timers` | `<keepalive> <hold>` | temporizadores de la sesión |
| `maximum-prefix` | `<n> [<pct>] [restart <min>]` | tira la sesión por encima de ese número de prefijos |
| `next-hop-self` |           | anuncia este equipo como próximo salto |
| `bfd`   | `[profile <nombre>]` | sigue la sesión por BFD, para que la falla sea de milisegundos y no de minutos; con `profile`, con los tiempos de ese perfil (vea [BFD](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3), sección BFD) |
| `shutdown` |           | mantiene la sesión caída, conservando la configuración |
| `peer-group` | `<nombre>` | coloca el vecino en un peer group |
| `capability extended-nexthop` |           | rutas IPv4 sobre una sesión IPv6; es lo que usa una sesión sin dirección en el enlace |

Dentro de `address-family`, el mismo vecino entiende `activate`, `route-map`, `prefix-list`, `soft-reconfiguration inbound`, `remove-private-AS`, `default-originate`, `advertise`, `maximum-prefix` y `next-hop-self`. Los dos últimos aparecen en las dos listas a propósito: valen por familia, y el enrutamiento acepta los dos lugares. `default-originate policy <política>` y `advertise` están en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN); en la configuración vigente `advertise` aparece como `advertise-map`, la forma en que lo guarda el enrutamiento.

Esa tabla es lo que `prismash` **verifica**. El BGP del enrutamiento entiende mucho más que eso, y lo que no está aquí se transmite sin leerse, lo cual es legítimo, y por eso sale marcado con `<- not checked` en `show this` y en `show configuration`. Note que `soft-reconfiguration inbound` está en la lista de la familia de direcciones y no en la lista de arriba: escrita directamente dentro de `router bgp`, sale marcada.

# Sesión sin dirección en el enlace (BGP unnumbered)

Un tránsito o un peering con un vecino directamente conectado no necesita un /30 en el enlace. La sesión levanta por la dirección de enlace local que ya tienen los dos lados, y el vecino es la **interfaz**:

```
router bgp 65000
 neighbor vppwan0 interface remote-as external
 address-family ipv4 unicast
  neighbor vppwan0 activate
 exit-address-family
 exit
```

`remote-as` va en la misma línea, y acepta `external`, `internal` o el número de AS. `external` es el caso común: sirve cualquier AS diferente del suyo, que es exactamente lo que se quiere en un enlace punto a punto donde el otro lado es quien dice quién es.

La forma con peer group es la misma:

```
 neighbor UPLINKS peer-group
 neighbor UPLINKS remote-as external
 neighbor vppwan0 interface peer-group UPLINKS
```

El nombre allí es el nombre con el que **el enrutamiento** conoce la interfaz, el mismo que vale en `passive-interface` y en las estrofas de OSPF e IS-IS. Una interfaz de `linux_cp` responde a más de un nombre, y quien escriba el nombre del dataplane recibe una advertencia que indica cuál es el otro:

```
warning: FRR knows this interface as vppwan0, not host-veth-vpp: written this
    way the session has nothing to run over
    neighbor host-veth-vpp interface remote-as external
```

Note el orden: **el motivo va primero y la sentencia rechazada va al final, en una línea propia**. No es estilo. La sentencia es lo que usted va a buscar en `show configuration` y volver a escribir, así que tiene que salir completa y de una sola pieza; el motivo es para leer, así que se corta al ancho de la consola. Con los dos en la misma línea, un nombre de route-map largo o un vecino IPv6 ponían la línea entre 104 y 264 columnas, y lo que se perdía en el corte era la mitad de cada uno.


:::warning
El enlace debe transportar los anuncios de router del vecino (router advertisement) para que el enrutamiento descubra la dirección de enlace local del otro lado. Así es como una sesión sin dirección encuentra con quién hablar; sin eso la sesión queda en Idle con AS 0, aun con toda la configuración correcta. Verifíquelo con `show bgp summary`.

De este lado no hay nada que habilitar: lo que llega por la interfaz se entrega al enrutamiento. Si la sesión queda en Idle con AS 0, lo que falta está del otro lado o en el camino: un vecino que no anuncia, o un enlace que no entrega el multicast de enlace local. `show bgp neighbors <interfaz>` muestra la dirección aprendida cuando llega, y `(unspec)` mientras no ha llegado.

:::

# Peer groups

Cuarenta peerings no son cuarenta estrofas. Se declara el grupo, se le asigna el AS, y los miembros heredan:

```
router bgp 65000
 neighbor IX peer-group
 neighbor IX remote-as 65100
 neighbor 200.150.9.10 peer-group IX
 neighbor 200.150.9.11 peer-group IX
 exit
```

Al completar `neighbor` con TAB, el equipo muestra los vecinos que existen con el AS del otro lado al costado, y marca qué nombres son grupos: un grupo no es un router, y buscarlo como si lo fuera cuesta tiempo.

## Quitar un vecino

`no neighbor <vecino>` quita el vecino entero: sus sentencias en cada familia de direcciones primero, y el `remote-as` y la pertenencia a un peer group al final, en un solo commit. Un peer group que algún miembro todavía cita se rechaza, con los miembros: el enrutamiento se llevaría los miembros junto con el grupo. También se rechaza un grupo que un rango de escucha todavía cita (abajo), con el rango. El `no` vale en el bloque en que se escribe - la misma dirección en `router bgp 65000` y en `router bgp 65000 vrf red` son dos vecinos.

## Aceptar vecinos de un rango

Un hub con una sesión por sucursal necesitaría un `neighbor` por sucursal, escrito en el hub cada vez que se agrega una. Un **rango de escucha** (*listen range*) lo invierte: el hub acepta la sesión abierta **desde** cualquier dirección de un prefijo, y esa sesión pasa a ser miembro de un peer group - toma el AS, el BFD, los timers y la política del grupo.

```
router bgp 4200000001
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  neighbor SPOKES maximum-prefix 100
  exit-address-family
 exit
```

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `bgp listen range <prefijo> peer-group <grupo>` | acepta sesiones de cualquier dirección del prefijo, como miembros del grupo; IPv4 o IPv6; puede repetirse | ninguno     |
| `bgp listen limit <1-65535>` | el máximo de sesiones que todos los rangos juntos pueden tener; la siguiente se rechaza | 100         |

`remote-as external` en el grupo acepta el AS que anuncie la sucursal, siempre que no sea el de este equipo. El hub nunca abre estas sesiones: cada sucursal configura el hub como un vecino común. El TAB completa el nombre del grupo después de `peer-group`.

El `commit check` rechaza, antes de tocar el enrutamiento:

* un rango cuyo grupo no fue declarado, o no tiene `remote-as` - las sesiones toman el AS de él;
* un prefijo con bits de host, como `10.9.9.1/24` - el enrutamiento guardaría `10.9.9.0/24`, y el equipo dice que se escriba así;
* dos rangos del mismo router que se superponen - una dirección pertenece a un solo rango.

En `show bgp summary`, una sesión aceptada de un rango aparece marcada con `*`, y una última línea las cuenta contra el límite (vea *Operar la sesión*).

# BGP en una VRF

Una VRF de cliente tiene su propio BGP, en `router bgp <AS> vrf <nombre>`, con los mismos vecinos, familias y políticas del bloque principal. La VRF tiene que existir en Linux: `vrf <nombre> table <n>` crea su dispositivo en la misma tabla del `vrf <n>` de las interfaces que están en ella ([Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)):

```
configure
 vrf red table 10
 interface enp2s0
  vrf 10
  exit
 router bgp 65000 vrf red
  neighbor 10.10.0.2 remote-as 65010
  address-family ipv4 unicast
   neighbor 10.10.0.2 activate
  exit-address-family
  exit
 commit
```

El AS local es el del bloque: el mismo AS vecino puede ser eBGP en un bloque e iBGP en otro, y el aviso de `maximum-prefix` (abajo) sigue eso. Las rutas pasan de una VRF a otra con `vrf-import`, por una política; vea [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN). Los nombres que empiezan por `prisma-` son de las VRFs del propio equipo: `vrf <nombre> table` los rechaza, y ninguna ruta entra en ellas ni sale de ellas por `vrf-import`.

La política y la operación de la sesión tienen página propia:

| Página | Qué trae |
|--------|----------|
| [BGP: política de enrutamiento, rechazos y avisos](/s/wiki/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD) | `policy-options` en BGP, los rechazos y los avisos |
| [BGP: validación de origen (RPKI) y operar la sesión](/s/wiki/doc/bgp-validacion-de-origen-rpki-y-operar-la-sesion-hKd8B2WxC8) | RPKI y los comandos para operar una sesión |

# La contraseña

`neighbor <dirección> password <contraseña>` es el secreto en sí, no un hash de él, y abre la sesión **en el otro router** también. Por eso no se vuelve a imprimir:

```
 neighbor 200.150.0.2 password <set, not shown>
```

Vale tanto en `show running-config` como en `show this` dentro del bloque. Esto es solo la visualización: la configuración guardada y las revisiones de rollback guardan el valor real, de lo contrario un rollback no podría restaurar la sesión, y por eso esos archivos no son legibles por cualquiera.

# Cómo verificar

* `show running-config` muestra la estrofa BGP tal como el equipo la lee de vuelta, con la contraseña omitida;
* `show this` dentro del bloque muestra solo lo que está en ese nivel;
* `show bgp summary` muestra las sesiones y cuántos prefijos trajo cada una;
* `show route` muestra lo que **reenvía**: una ruta que BGP aprendió y no está allí no mueve ningún paquete.

# Vea también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3): prefix-lists, políticas y el prefijo público de un pool
* [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN): todo lo que acepta `policy-options`, y dónde se aplica una política
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3): cómo se aplica y se deshace un cambio
* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — un diseño completo con rangos de escucha, BFD, dos hubs y la política que separa el overlay
