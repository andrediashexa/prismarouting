# Interfaz: subinterfaces, VRF, túneles, bundles y loopbacks

Interfaces que no son solo un puerto: subinterfaces y VLAN, VRF, túneles, bundles LACP y loopbacks. Esta página forma parte de [Configuración de interfaz](/s/wiki/doc/configuracion-de-interfaz-5s5Ar68nsg).

## Loopbacks

Una dirección en un puerto físico desaparece junto con el puerto. Un `router-id` de BGP, de OSPF o de IS-IS, un `update-source` de iBGP que sobrevive a la caída de un enlace, una dirección de origen de SNMP o de log que no cambia de lugar: todos quieren una interfaz que esté siempre activa.

**Nombrar un loopback es lo que lo crea**, de la misma forma que nombrar una subinterfaz: no hay nada más en el equipo desde donde crearlo.

```
configure
 interface loop0
  ipv4 address 10.99.0.1/32
  description router-id, que un puerto no se lleva consigo
  exit
 commit
```

El loopback entra en Linux y en el enrutamiento con su propio nombre, `loop0`, sin ninguna línea adicional, como cualquier otra interfaz.

`loop<n>` es la grafía del propio dataplane, y el número que usted escriba es el número que recibe: `loop3` produce `loop3`, y no el siguiente libre. Así la configuración y `show interface` no pueden discrepar sobre cómo se llama.

`no interface loop0` deshace todo el camino: dirección, par e interfaz. Un **puerto físico** sigue siendo rechazado: no es algo que una configuración pueda eliminar, y aceptar las palabras prometería lo que el `commit` no entrega.

## Bundles LACP (802.3ad)

Dos o más puertos se convierten en una sola interfaz, `ae<n>`, como en Junos. El bundle se crea cuando se nombra, igual que un loopback, y cada puerto entra con `member`:

```
configure
 interface ae0
  member enp4s0
  member enp5s0
  lacp rate fast
  ipv4 address 10.9.0.1/24
  exit
 commit
```

| Comando | Qué hace | Predeterminado |
|---------|----------|----------------|
| `member <puerto>` | un puerto en el bundle; se puede repetir |                |
| `lacp mode active\|passive` | quién inicia la negociación | `active`       |
| `lacp rate fast\|slow` | LACP cada segundo o cada 30 | `slow`         |
| `load-balance l2\|l23\|l34` | cómo se reparten los flujos entre los miembros | `l34`          |
| `no member <puerto>` | saca el puerto del bundle |                |
| `no interface ae0` | deshace el bundle; los puertos vuelven a ser puertos |                |

Las direcciones, la MTU, la descripción, OSPF, BGP y el lado del CGNAT van en `ae0`, nunca en los miembros. El `commit` rechaza un miembro que el equipo no tiene, un puerto en dos bundles y un miembro con configuración propia.

Cambiar `lacp mode`, `lacp rate` o `load-balance` rehace el bundle: el balanceo se fija en la creación, y el modo y el ritmo en la entrada de cada miembro. Por eso el cambio tira el bundle por un instante, y es mejor hacerlo en una ventana.

`show lacp` muestra el estado de cada miembro. Un miembro que está en el bundle aparece con `MUX-state: COLLECTING_DISTRIBUTING`.

Medido en un laboratorio contra un bond 802.3ad de Linux: los dos miembros negociaron y quedaron agregados en ambos lados, el tráfico atravesó el bundle y siguió atravesándolo con un miembro cortado.

## Túneles GRE e IPIP

`interface tun<n>` (de `tun0` a `tun1023`) crea un túnel, igual que un loopback o un bundle: el túnel nace cuando se lo nombra y se va con `no interface tun<n>`. Lo que es - GRE o IPIP, sus dos extremos y la tabla por la que viajan los paquetes de afuera - viene de las líneas `tunnel`; el resto (direcciones, `vrf`, `mtu`, `tcp-mss`, OSPF) es igual al de cualquier interfaz. **GRE e IPIP no cifran nada**, y el equipo lo dice en toda pantalla que muestra un túnel. La página [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) tiene la referencia completa. Con `tunnel source <interface>` el origen del túnel es la dirección que tenga esa interfaz, y el túnel sigue una concesión DHCP que cambia de dirección.

## Subinterfaces y VLAN

**Cómo se crea una, de principio a fin.** Basta con escribir un nombre que el equipo todavía no tiene, en el formato `<padre>.<tag>`: eso es lo que crea la subinterfaz. El `?` lo indica en la línea debajo de la lista de interfaces: ofrece las que existen, y la nota de abajo dice qué nombres crean una nueva.

```
prisma> configure
prisma# [edit] interface enp3s0.100
prisma# [edit interface enp3s0.100] vlan 100
prisma# [edit interface enp3s0.100] ipv4 address 100.64.0.1/22
prisma# [edit interface enp3s0.100] exit
prisma# [edit] commit
commit complete
```

Después de eso la subinterfaz existe en el dataplane, lleva la tag y recibe su propio par en Linux con el mismo nombre, como toda interfaz que tiene un bloque; así Linux y el enrutamiento la ven con la dirección:

```
prisma> show interface
  Interface                  State  MTU    Address             Linux
  enp3s0                     up     1500   192.0.2.198/24      tap4096 enp3s0
  enp3s0.100                 up     1500   100.64.0.1/22       tap4096.100 enp3s0.100
```

**Si el padre está en** `**shutdown**`**, la subinterfaz queda esperando, y el** `**commit**` **pasa de todos modos.** VPP no levanta una subinterfaz mientras la interfaz padre está down, así que el equipo no lo intenta y lo dice:

```
warning: interface enp4s0.100: left shut down
    the dataplane will not bring a sub-interface up while its parent is down,
    and enp4s0 is shut down; 'no shutdown' on enp4s0 brings both up
```

Un `no shutdown` en el padre levanta las dos. Es una advertencia y no un rechazo: el `commit` aplica el resto normalmente.

**El padre debe existir.** `interface ens99.100` en un equipo sin `ens99` se rechaza en el `commit`, nombrando al padre:

```
error: interface ens99.100: its parent ens99 is not on this box
error: candidate did not pass validation; nothing applied
```

Una subinterfaz es una interfaz: todo lo de la tabla anterior vale dentro de ella.

```
interface enp3s0.100
 vlan 100
 ipv4 address 100.64.0.1/22
 exit

interface enp3s0.200
 vlan 200 inner 10
 exit
```

`no interface enp3s0.100` elimina la subinterfaz **y lo que estaba en ella**: una dirección dejada atrás describiría un puerto que no existe.


:::warning
**El número después del punto tiene que ser igual a la tag externa.** `enp3s0.7` con `vlan 100` se rechaza.

El equipo nombra la subinterfaz por la tag, y la configuración vigente se lee del equipo. Si los dos nombres pudieran divergir, usted leería un nombre y el equipo tendría otro.

:::


:::warning
**La tag va de 1 a 4094, en las dos posiciones.** `vlan 0`, `vlan 4095` y cualquier número por encima se rechazan en el momento en que usted lo escribe - y lo mismo vale para la tag interna, `vlan 100 inner 0` y `vlan 100 inner 4095`.

```
error: vlan 4095 out of range (1-4094): 802.1Q reserves 0 and 4095
```

El cero y el 4095 están reservados por el propio 802.1Q: cero es el marcado de prioridad, una trama que lleva el encabezado de tag y ninguna VLAN dentro, y 4095 no es asignable. Ningún switch del otro lado entrega ninguno de los dos, así que una subinterfaz construida sobre ellos parece configurada y no transporta nada.

:::

En una subinterfaz de dos tags (`inner`), las tramas que llegan con **más** de dos tags y el mismo par externo/interno también coinciden. Si su diseño depende de coincidir exactamente con dos, confirme el comportamiento antes de ponerlo en producción.

## VRF

```
interface enp3s0
 vrf 7
 ipv4 address 10.7.0.1/24
 exit
```

La tabla es numérica, igual que la de un pool: un número, un significado. La tabla 0 es la predeterminada y no necesita escribirse.

Mover una interfaz de VRF **se lleva las direcciones consigo**: se eliminan, la interfaz cambia de tabla, y las direcciones vuelven. Usted escribe solo la línea del `vrf`; el resto es consecuencia.

### La VRF de Linux: `vrf <nombre> table <n>`

```
vrf red table 10
interface enp3s0
 vrf 10
 ipv4 address 10.10.0.1/24
 exit
```

El enrutamiento llama a una VRF por su **nombre** —`router bgp 65000 vrf red`, el bloque `vrf red` con sus estáticas— y encuentra su tabla mediante un dispositivo VRF de Linux con ese nombre. `vrf red table 10` crea ese dispositivo en la tabla 10, la misma del `vrf 10` de las interfaces, y coloca en él el lado Linux de cada una de esas interfaces (el par de linux_cp, o el `linux-name`). Después del commit el BGP de la VRF se levanta sin ningún paso en Linux.

| Usted hace | En Linux |
|------------|----------|
| `vrf red table 10` | crea `red` en la tabla 10 y lo activa |
| `vrf 10` en una interfaz | su lado Linux entra en `red` |
| `no vrf` en una interfaz | su lado Linux sale de `red` |
| `no vrf red table` | elimina `red`; las interfaces salen con él |

Sin `table`, `vrf red` sigue siendo el bloque del enrutamiento, como antes.

Se rechazan: nombres que empiezan con `prisma-` (la `prisma-bp` es del propio equipo), el nombre `default`, las tablas 253 a 255 del propio Linux, una tabla que ya es de otra VRF y la tabla de la `prisma-bp` (128). La `prisma-bp` no aparece en `show running-config` y nunca se toca.

Las VRF aparecen en `show running-config` leídas de Linux, y el archivo guardado las vuelve a crear en el arranque, antes de que el enrutamiento las necesite.

### La gestión en una VRF propia

El paso a paso está en [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X).

Para que la tabla principal lleve la default de los suscriptores y la gestión siga accesible por su propio gateway, la placa de gestión va a una VRF como cualquier interfaz, con sus rutas (las dos default, IPv4 e IPv6, y cualquier otra red de gestión) en el bloque `vrf` del enrutamiento, y `system` > `management` > `vrf` le indica al equipo que sus servicios viven ahí:

```
vrf mgmt table 100
interface enp1s0
  vrf 100
  exit
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 ipv6 route ::/0 2001:db8:6::1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254
 exit
system
 management
  vrf mgmt
  exit
 exit
```

El `router static` es solo la tabla principal. La ruta estática de una VRF va en su bloque `vrf <nombre>`, cerrado con `exit` o `exit-vrf`.

Hágalo con `commit confirmed 10` y confirme con `commit` después de volver a entrar por la dirección de gestión, por IPv4 y por IPv6. Si la sesión se cae, nadie confirma y el rollback lo deshace todo: la VRF, las reglas y los ajustes del kernel. El equipo vuelve a responder por la tabla principal.

Hasta la 0.152.5, justo después de que la placa entraba en la VRF, su dirección IPv6 podía quedar sin respuesta durante más de 20 segundos, a veces hasta que el equipo hablara primero con el gateway: el dataplane descartaba las solicitudes de vecino que llegaban por multicast a una interfaz movida de tabla. A partir de la 0.152.6 responde ya a la primera, en esa VRF y en cualquier otra.

Hasta la 0.152.6, en un equipo ocupado, quitar la VRF (un `commit confirmed` que expiró, por ejemplo) y volver a ponerla podía dejar la default IPv6 de la VRF fuera de Linux hasta que FRR se reiniciara: zebra se quedaba con la ruta conectada de la placa inactiva. A partir de la 0.152.7 el equipo cambia la placa de VRF sin ninguna dirección en ella, espera a que zebra se ponga al día antes de devolver las direcciones y solo elimina una VRF después de que zebra la suelte. Vale para la gestión y para la VRF de cualquier cliente. Si zebra tarda más de 10 segundos, el commit continúa y lo advierte, y `show log` guarda lo que todavía tenía.

**Placa de gestión que el dataplane no tiene** (desde la 0.155.19). En una máquina virtual la placa de gestión suele ser una virtio que Linux se queda al lado de las placas que toma el dataplane, como la `enp1s0` con la dirección que el instalador puso en `/etc/network/interfaces.d/prisma-routing`. Entra en la VRF de la misma manera, con `interface enp1s0` y `vrf 100`: el equipo mueve solo su lado Linux, se lleva las direcciones y la ruta default del instalador, y pone esa default en la tabla de la VRF como el camino de vuelta. Un `commit confirmed` que expira la vuelve a sacar, con la default de vuelta en la tabla principal, y SSH vuelve a responder por ella. Hasta la 0.155.18 ese commit pasaba el `commit check` y fallaba al aplicarse (`the dataplane does not have it`), y con la gestión en la tabla principal la default del instalador le ganaba a la del `router static`: el dataplane se quedaba sin default para los abonados. En una placa así el bloque acepta solo `vrf`; direcciones, MTU, descripción y protocolos de enrutamiento quedan en Linux, y `commit check` los rechaza, como rechaza un nombre que no tienen ni el dataplane ni Linux y una `vrf` cuya tabla ningún `vrf <nombre> table <n>` crea. Por el mismo camino, una interfaz de Linux puesta en una VRF a mano pasa a formar parte de la configuración: un `rollback` a una revisión sin ella la saca de la VRF.

| Qué | Por dónde va |
|-----|--------------|
| SSH, API, SNMP y prisma-web entrando, IPv4 e IPv6 | por la VRF de gestión; la respuesta sigue a la conexión |
| DNS, NTP, descarga de `system upgrade`, traps, `system logging`, export del contenedor de log | por las rutas de la gestión, a menos que la tabla principal tenga una ruta específica para el destino |
| IPFIX por UDP generado por el dataplane | por la tabla principal: VPP lo envía por su cuenta. Un colector detrás de la gestión necesita una ruta específica en la principal, o el export por TCP |

Sin `system` > `management` > `vrf mgmt` la placa queda en la VRF y el equipo **no** responde por ella: los servicios escuchan en la tabla principal, y el snmpd y el sshd que escuchan en la dirección de gestión ni siquiera arrancan. Con él, el equipo activa `tcp_l3mdev_accept`/`udp_l3mdev_accept`, `ip_nonlocal_bind` (IPv4 e IPv6) y `keep_addr_on_down` de IPv6, y coloca dos reglas por familia para su propio tráfico - en el commit y en cada arranque, antes de que arranquen snmpd, sshd y la API. `show system management` muestra lo que está configurado y lo que está vigente en el host. `no vrf` dentro de `management` devuelve todo a la tabla principal. `commit check` rechaza una VRF que la configuración no crea, o sin ninguna interfaz dentro.

Para que el SSH responda solo en la gestión, IPv4 e IPv6, liste sus dos direcciones en `ssh listen-address` (desde la 0.152.5), como en `snmp` y en `api`: `ssh listen-address 192.0.2.10 2001:db8:6::10`. Con la gestión en la VRF, el `commit` acepta esas direcciones aunque estén en la VRF, porque `ip_nonlocal_bind` permite que sshd escuche en ellas; sin el `vrf` en `management`, las rechaza.

# Ver también

* [Configuración de interfaz](/s/wiki/doc/configuracion-de-interfaz-5s5Ar68nsg) — la página que reúne este tema
