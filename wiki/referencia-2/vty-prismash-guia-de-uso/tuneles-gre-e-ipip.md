# Túneles GRE e IPIP

Cómo se configura un túnel GRE o IPIP en el equipo, qué hace cada una de sus líneas y qué muestran las pantallas sobre él. Para quienes van a unir dos equipos - o el equipo y un router de otro fabricante - por un túnel y correr BGP u OSPF por dentro.


:::warning
**GRE e IPIP no cifran nada.** Lo que pasa por el túnel atraviesa la red de abajo en claro. En un circuito privado (MPLS, una fibra propia) ese es el diseño; por internet, quien esté en el camino lee y altera el tráfico. El equipo dice `NOT ENCRYPTED` en toda pantalla que muestra un túnel así. Para un túnel cifrado, `tunnel mode wireguard` tiene página propia, [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0); también `tunnel mode ipsec` y el GRE protegido por IPsec: [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc).

:::

## Un túnel, de principio a fin

Un túnel es una interfaz `tun<n>`, de `tun0` a `tun1023`. Nace cuando se lo nombra, como un loopback o un bundle, y se va con `no interface tun<n>`:

```
configure
 interface enp1s0
  vrf 10
  ipv4 address 192.0.2.1/30
  exit
 interface tun0
  tunnel mode gre
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel underlay vrf 10
  ipv4 address 10.255.0.1/30
  mtu 1476
  tcp-mss 1436
  exit
 commit
```

Aquí la WAN (`enp1s0`) está en la tabla 10, y el túnel usa esa tabla para los paquetes de afuera; la dirección del propio túnel, y las rutas que pasan por él, quedan en la tabla principal.

## Las líneas del túnel

Solo un `tun<n>` acepta estas líneas; en un puerto se rechazan.

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel mode gre\|ipip` | el tipo de túnel: GRE (RFC 2784) o IP dentro de IP (RFC 2003) | ninguno; obligatorio |
| `tunnel source <dirección\|interface>` | el extremo de este equipo, la dirección de origen de los paquetes de afuera. Con el nombre de una interfaz, el origen es la dirección que tenga. | ninguno; obligatorio |
| `tunnel destination <dirección>` | el otro extremo | ninguno; obligatorio, de la misma familia que el origen |
| `tunnel underlay vrf <id>` | la tabla por la que se enrutan los paquetes de afuera | `0`, la tabla principal |
| `no tunnel mode`, `no tunnel source`, `no tunnel destination`, `no tunnel underlay` | quita la línea |             |

El resto del bloque es el de cualquier interfaz, y significa lo mismo: `ipv4 address` e `ipv6 address` (pueden repetirse), `vrf <id>` - la tabla donde quedan las direcciones del túnel y lo que viaja dentro de él -, `mtu`, `shutdown`, `description`, `urpf`, y el OSPF de la interfaz (`ip ospf ...`).

**Cambiar el tipo, uno de los extremos o la tabla de abajo rehace el túnel** en el mismo `commit`: se borra y se crea de nuevo, y vuelve con las direcciones, la MTU, el MSS y la VRF que tenía. Las sesiones que pasan por él caen por un instante.

## Un origen que sigue a una interfaz

En un enlace cuya dirección llega por DHCP, el origen no es una dirección fija. `tunnel source <interface>` dice que el origen es la dirección que esa interfaz tenga ahora:

```
interface tun0
 tunnel mode gre
 tunnel source enp3s0
 tunnel destination 203.0.113.2
 ipv4 address 10.255.0.1/30
 exit
```

Cuando la concesión cambia la dirección, el equipo rehace el túnel a partir de la nueva, solo, en un segundo y medio aproximadamente. Un túnel configurado antes de que llegue la concesión se crea sin origen, no envía nada, y se rehace cuando aparece la dirección. Mientras la interfaz no tiene dirección, el túnel queda como está. `show tunnel` muestra el origen y de quién es: `192.0.2.106, enp3s0's, followed`.

**El otro extremo de un GRE o IPIP no se entera.** Identifica el túnel por los dos extremos, y los paquetes de la dirección nueva no coinciden con nada allí hasta que se cambie su `tunnel destination`. El `commit check` avisa:

```
warning: interface tun0: no address on its source yet
    enp3s0 holds none now; tun0 is made, sends nothing, and is made again from
    the address enp3s0 takes
warning: interface tun0: the far end is not told a new lease
    tun0 follows enp3s0's lease on this end; a GRE far end has no way to learn
    the new address, and its 'tunnel destination' must be changed there;
    WireGuard and IPsec learn it
```

Medido en laboratorio: con el otro extremo cambiado enseguida, el tráfico volvió 3,5 a 5 segundos después del cambio de dirección, en GRE y en IPIP. Para un enlace cuya dirección cambia, prefiera WireGuard o IPsec, que aprenden la dirección nueva solos.

## La tabla de abajo y la de arriba

| Tabla | Dónde se indica | Para qué |
|-------|-----------------|----------|
| la de abajo (*underlay*) | `tunnel underlay vrf <id>` en el túnel, y `vrf <id>` en la WAN | donde están las direcciones de los extremos y la ruta hasta el otro equipo |
| la de arriba (*overlay*) | `vrf <id>` en el túnel, o nada para la principal | donde están la dirección del túnel y las rutas aprendidas por dentro de él |

Separar las dos impide que una ruta por defecto aprendida por el túnel se vuelva la ruta hasta el extremo del propio túnel. El origen del túnel tiene que ser una dirección de una interfaz en la tabla de abajo; si no lo es, el `commit check` avisa:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

## MTU y MSS

Todo paquete que entra en el túnel gana un encabezado:

| Tipo | Sobre IPv4 | Sobre IPv6 |
|------|------------|------------|
| GRE  | 24 bytes   | 44 bytes   |
| IPIP | 20 bytes   | 40 bytes   |

Un túnel creado sin `mtu` queda en 1500, como cualquier interfaz; en una WAN de 1500 los paquetes llenos salen entonces fragmentados. `mtu 1476` en un GRE (o `mtu 1480` en un IPIP) hace que quepan. El `tcp-mss <n>` baja el MSS que pide TCP en los dos sentidos - el IPv6 queda 20 por debajo - y vale en cualquier interfaz, no solo en un túnel. Medido en laboratorio: un SYN que salió con MSS 1360 llegó al otro lado con 1300, bajo `tcp-mss 1300`.

## Enrutamiento por dentro

El túnel entra en Linux con su propio nombre, como cualquier interfaz con bloque, así que BGP, OSPF y BFD lo ven sin nada más:

```
interface tun0
 ip ospf network point-to-point
 ip ospf bfd
 exit
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 neighbor 10.255.0.2 bfd
 exit
```

Medido en laboratorio con dos equipos, la WAN en la tabla 10, un túnel GRE y uno IPIP: BGP establecido y OSPF `Full` por los dos, BFD arriba por los dos, las rutas de cada protocolo en la tabla de reenvío y tráfico entre los equipos - y de nuevo, igual, después de `save`, de los dos equipos reiniciados y de la configuración guardada cargada.

## En un equipo que también hace CGNAT


:::warning
**El tráfico de un suscriptor que entra en el túnel se traduce.** El otro lado ve la dirección del pool, no la del suscriptor, y no puede llegar hasta él. Los paquetes del propio túnel no se ven afectados. Para que el tráfico del túnel no se traduzca, el pool necesita `bypass destination <red del otro lado>`. El equipo no lo hace solo; `show tunnel` lo recuerda en un equipo que tiene pool.

:::

## Lo que muestran las pantallas

`show tunnel`, o `show tunnel tun0` para uno solo:

```
prisma> show tunnel
  tun0  gre, NOT ENCRYPTED
    source        192.0.2.1
    destination   192.0.2.2
    underlay vrf  10
    state         up
    addresses     10.255.0.1/30
    mtu           1476, 1500 on the underlay (24 bytes of gre)
    linux         tun4099 tun0
    tcp-mss       1436
    encryption    none: what this tunnel carries crosses the underlay in clear
```

* `show interface` lista el túnel con las otras interfaces y dice debajo de la tabla `tun0: tunnel, gre, NOT ENCRYPTED; 'show tunnel' says more`;
* `show interface tun0` trae la línea `tunnel` con el tipo y los extremos, junto a los contadores;
* `show running-config` muestra el bloque como el equipo lo lee de vuelta;
* en SNMP, el túnel es una fila propia de la IF-MIB, con `ifType` `tunnel(131)` y el nombre `tun0`;
* en la API de gestión, la interfaz tiene `kind` `tunnel`, y las líneas `tunnel` vienen en el área `tunnels`.

## Lo que rechaza el `commit check`

| Rechazo | Por qué |
|---------|---------|
| `interface tun0: no tunnel mode` (o `source`, `destination`) | el túnel se crea con las tres a la vez |
| `interface tun0: source and destination differ in family` | el paquete de afuera tiene un solo encabezado, IPv4 o IPv6 |
| `interface tun0: source and destination are one address` | una dirección no puede ser los dos extremos |
| `interface tun1: a tunnel already made` | dos túneles del mismo tipo, con los mismos extremos y la misma tabla, son un solo túnel para el equipo; un GRE y un IPIP entre las mismas direcciones pueden coexistir |
| `only a tun<n> tunnel takes tunnel statements` | una línea `tunnel` en un puerto, un loopback o un bundle |

# Vea también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — direcciones, VRF, MTU y el resto del bloque
* [Multi-tenant con VRF](/s/wiki-es/doc/multi-tenant-con-vrf-VtS5k4vFue) — tablas separadas en el mismo equipo
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — el vecino y el BFD
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el `bypass destination`
