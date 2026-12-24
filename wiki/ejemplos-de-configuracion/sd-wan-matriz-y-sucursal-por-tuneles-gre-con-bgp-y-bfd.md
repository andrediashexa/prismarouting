# SD-WAN: matriz y sucursal por túneles GRE con BGP y BFD

Una matriz y una sucursal conectadas por túneles GRE con eBGP y BFD, con dos hubs: la pérdida de un túnel o de un hub mueve el tráfico en menos de un segundo, y nada de lo que está fuera de los túneles (la WAN, la ruta por defecto del proveedor) entra en lo que está dentro, ni al revés.

## Qué va a montar

```mermaid
flowchart TB
    HA["Hub A · principal<br/>AS 4200000001<br/>LAN 10.1.0.0/24"]
    HB["Hub B · reserva<br/>AS 4200000002<br/>LAN 10.2.0.0/24"]
    F1["Sucursal 1<br/>AS 4200000011<br/>LAN 10.11.0.0/24"]
    F1 ==>|"tun0 · GRE · eBGP + BFD<br/>10.255.1.0/30"| HA
    F1 ==>|"tun1 · GRE · eBGP + BFD<br/>10.255.2.0/30"| HB
```

Un AS privado por sitio (rango 4200000000 a 4294967294), eBGP en cada túnel y BFD en cada sesión. El hub no nombra ninguna sucursal: acepta toda sesión que venga del rango de los túneles, así que agregar una sucursal solo toca la sucursal. El hub B anuncia con su AS repetido una vez, y por eso el hub A es el principal.

## La configuración completa

La política es la misma en cada equipo: lo que va dentro de los túneles son solo las LAN de los sitios, y `default-action reject` hace de esto una garantía, no una lista de las fugas que alguien recordó.

### Hub A

```
interface enp1s0
 description wan
 ipv4 address 192.0.2.10/24
 no shutdown
 exit
interface enp2s0
 description lan-matriz
 ipv4 address 10.1.0.1/24
 no shutdown
 exit
interface tun0
 description filial-1
 tunnel mode gre
 tunnel source 192.0.2.10
 tunnel destination 198.51.100.2
 ipv4 address 10.255.1.1/30
 mtu 1476
 tcp-mss 1436
 exit
policy-options
 as-path LOCAL ^$
 prefix-list UNDERLAY
  0.0.0.0/0
  192.0.2.0/24
  198.51.100.0/24
  203.0.113.0/24
  exit
 policy-statement OVERLAY-IN
  term underlay
   from prefix-list UNDERLAY
   then reject
   exit
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   then accept
   exit
  default-action reject
  exit
 policy-statement OVERLAY-OUT
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   then accept
   exit
  default-action reject
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 192.0.2.254 description wan
 exit
router bgp 4200000001
 bgp router-id 10.1.0.1
 neighbor SPOKES peer-group
 neighbor SPOKES remote-as external
 neighbor SPOKES bfd
 neighbor SPOKES timers 3 9
 bgp listen range 10.255.1.0/24 peer-group SPOKES
 bgp listen limit 10
 address-family ipv4 unicast
  network 10.1.0.0/24
  neighbor SPOKES maximum-prefix 100
  neighbor SPOKES import OVERLAY-IN
  neighbor SPOKES export OVERLAY-OUT
  exit-address-family
 exit
```

### Sucursal 1

```
interface enp1s0
 description wan
 ipv4 address 198.51.100.2/30
 no shutdown
 exit
interface enp2s0
 description lan-filial-1
 ipv4 address 10.11.0.1/24
 no shutdown
 exit
interface tun0
 description hub-a
 tunnel mode gre
 tunnel source 198.51.100.2
 tunnel destination 192.0.2.10
 ipv4 address 10.255.1.2/30
 mtu 1476
 tcp-mss 1436
 exit
interface tun1
 description hub-b
 tunnel mode gre
 tunnel source 198.51.100.2
 tunnel destination 203.0.113.10
 ipv4 address 10.255.2.2/30
 mtu 1476
 tcp-mss 1436
 exit
policy-options
 as-path LOCAL ^$
 prefix-list UNDERLAY
  0.0.0.0/0
  192.0.2.0/24
  198.51.100.0/24
  203.0.113.0/24
  exit
 policy-statement OVERLAY-IN
  term underlay
   from prefix-list UNDERLAY
   then reject
   exit
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   then accept
   exit
  default-action reject
  exit
 policy-statement OVERLAY-OUT
  term tunnels
   from route-filter 10.255.0.0/16 orlonger
   then reject
   exit
  term lans
   from route-filter 10.0.0.0/8 upto /24
   from as-path LOCAL
   then accept
   exit
  default-action reject
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description wan
 exit
router bgp 4200000011
 bgp router-id 10.11.0.1
 neighbor HUBS peer-group
 neighbor HUBS remote-as external
 neighbor HUBS bfd
 neighbor HUBS timers 3 9
 neighbor HUBS timers connect 5
 neighbor 10.255.1.1 peer-group HUBS
 neighbor 10.255.2.1 peer-group HUBS
 address-family ipv4 unicast
  network 10.11.0.0/24
  neighbor HUBS maximum-prefix 100
  neighbor HUBS import OVERLAY-IN
  neighbor HUBS export OVERLAY-OUT
  exit-address-family
 exit
```

El hub B es igual al A con su AS, su LAN, su túnel (`10.255.2.1/30`), su rango (`10.255.2.0/24`) y, en el término `lans` del `OVERLAY-OUT`, `set as-path-prepend 4200000002`: eso es lo que lo hace reserva. Cada sucursal nueva es una copia de la Sucursal 1 con su AS, su LAN y su par de direcciones de túnel.

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `192.0.2.10`, `198.51.100.2`, `203.0.113.10` | las direcciones de WAN del hub A, de la sucursal y del hub B | son el underlay: los túneles necesitan ruta entre ellas |
| `192.0.2.0/24` y vecinos en `UNDERLAY` | sus prefijos de WAN | todo lo que está en esa lista se rechaza desde dentro de los túneles |
| `10.0.0.0/8`, `10.255.0.0/16` | el espacio de sus LAN y el de las subredes de los túneles | `upto /24` acepta LAN hasta /24 |
| `timers connect 5` | manténgalo   | solo la sucursal abre la sesión, y sin eso un hub que vuelve espera dos minutos por las sucursales |
| `mtu 1476`, `tcp-mss 1436` | manténgalo en GRE sobre Ethernet | 1500 menos los 24 bytes del GRE |


:::warning
**Una sucursal de otro fabricante solo puede anunciar su LAN.** Si anuncia la WAN, las subredes de los túneles o una ruta por defecto, el `OVERLAY-IN` de los hubs la descarta, y eso es lo que se quiere.

:::


:::info
**De sucursal a sucursal pasa por el hub.** No hay túnel entre sucursales: el tráfico sube al hub y baja a la otra. El hub necesita capacidad para eso.

:::

## Cómo aplicar


1. `configure` y pegue el bloque de cada equipo en el suyo; el BGP y la política van como la VTY los conoce, y la verificación definitiva es el `commit check`.
2. `commit check`, después `commit`. Con acceso remoto, `commit confirmed 5`.
3. `save` en cada equipo.

# Cómo comprobar

```
prisma> show interface terse
prisma> show bgp summary
```

* `show interface terse` muestra `tun0` y `tun1` `up`, con las direcciones de los túneles.
* Cada sesión BGP con los hubs aparece establecida, y el BFD está arriba en cada una.


:::success
Derribar el túnel del hub A mueve el tráfico de la sucursal al hub B en menos de un segundo, y la vuelta del hub A le devuelve el tráfico.

:::

# Véase también

* [SD-WAN: hub e filiais com BGP](/s/wiki/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — el diseño, la política y lo que cuesta cada falla
* [Túneis GRE e IPIP](/s/wiki/doc/tuneles-gre-e-ipip-yWOBnXRzat) — las líneas del túnel
* [Configuração de BGP](/s/wiki/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos y políticas
