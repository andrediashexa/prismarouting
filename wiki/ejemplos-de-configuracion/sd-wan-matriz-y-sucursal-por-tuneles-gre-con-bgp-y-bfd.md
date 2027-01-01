# SD-WAN: matriz y sucursal por túneles GRE con BGP y BFD

Este ejemplo conecta una casa matriz y una sucursal por túneles GRE, con dos hubs. La pérdida de un túnel o de un hub mueve el tráfico en menos de un segundo, y nada de lo que está fuera de los túneles (la WAN, la ruta por defecto del proveedor) entra en lo que está dentro, ni al revés.


:::info
**En pocas palabras:** cada sitio tiene un AS privado. La sucursal levanta un túnel **GRE** con cada hub y habla **eBGP** con **BFD** en cada uno. Una política igual en todos los equipos deja pasar por los túneles solo las LAN de los sitios.

:::

# El escenario

* **GRE** es un túnel: envuelve los paquetes entre dos equipos por encima de internet (el **underlay**, la red de abajo). Lo que pasa dentro de los túneles es el **overlay**.
* **eBGP** es el BGP entre sistemas autónomos (AS) diferentes; aquí, cada sitio es un AS.
* **BFD** es un "latido" rápido entre dos equipos: detecta en menos de un segundo que el otro lado desapareció, mucho antes que los temporizadores de BGP.

Observe que la sucursal tiene dos túneles, uno hacia cada hub, y que el hub B es de reserva porque anuncia un camino más largo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TB
    subgraph matriz["Casa matriz"]
        HA(["<b>Hub A · principal</b><br/><small>AS 4200000001<br/>LAN 10.1.0.0/24<br/>WAN 192.0.2.10</small>"])
        HB(["<b>Hub B · reserva</b><br/><small>AS 4200000002<br/>LAN 10.2.0.0/24<br/>WAN 203.0.113.10</small>"])
    end
    F1(["<b>Sucursal 1</b><br/><small>AS 4200000011<br/>LAN 10.11.0.0/24<br/>WAN 198.51.100.2</small>"])
    F1 == "tun0 · GRE 10.255.1.0/30<br/>eBGP + BFD: camino preferido" ==> HA
    F1 == "tun1 · GRE 10.255.2.0/30<br/>eBGP + BFD: AS repetido, reserva" ==> HB
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class HA,HB,F1 prisma
```

Tres decisiones del diseño:

* **Un AS privado por sitio**, del rango 4200000000 a 4294967294.
* **El hub no nombra ninguna sucursal.** Acepta toda sesión que venga del rango de los túneles, así que agregar una sucursal solo toca la sucursal.
* **El hub B anuncia con su AS repetido una vez.** El camino a través de él parece más largo, y por eso el hub A es el principal.

# La configuración completa

La política es la misma en todo equipo: lo que va dentro de los túneles son solo las LAN de los sitios. El `default-action reject` hace de esto una garantía, y no una lista de las fugas que alguien recordó.

## Hub A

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

## Sucursal 1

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

## Hub B y las próximas sucursales

El hub B es igual al A con su AS, su LAN, su túnel (`10.255.2.1/30`), su rango (`10.255.2.0/24`) y, en el término `lans` del `OVERLAY-OUT`, `set as-path-prepend 4200000002`: eso es lo que lo hace de reserva.

Cada sucursal nueva es una copia de la Sucursal 1 con su AS, su LAN y su par de direcciones de túnel.

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` (wan) y `enp2s0` (lan) | La dirección en internet (underlay) y la de la red local del sitio |
| `interface tun0` / `tun1` | El túnel GRE: de dónde sale (`tunnel source`), hacia dónde va (`tunnel destination`) y la dirección dentro del túnel. `mtu 1476` y `tcp-mss 1436` descuentan el encabezado del GRE |
| `as-path LOCAL ^$` | Coincide con rutas de AS-path vacío, es decir, las originadas en el propio equipo |
| `prefix-list UNDERLAY` | La ruta por defecto y los prefijos de WAN: todo lo que es "de afuera" |
| `policy-statement OVERLAY-IN` | Lo que se acepta de los túneles: rechaza el underlay, rechaza las subredes de los túneles, acepta LAN de `10.0.0.0/8` hasta /24 y rechaza el resto |
| `policy-statement OVERLAY-OUT` | Lo que se anuncia en los túneles: solo LAN. En la sucursal, `from as-path LOCAL` lo limita a la LAN de la propia sucursal, que así no le pasa a un hub lo que aprendió del otro |
| `router static` | La ruta por defecto por la WAN, fuera de los túneles |
| `router bgp` en el hub | Peer-group `SPOKES` con `bgp listen range 10.255.1.0/24`: acepta sesión de cualquier sucursal en ese rango, hasta `bgp listen limit 10`. BFD activado, `timers 3 9`, como máximo 100 prefijos por vecino |
| `router bgp` en la sucursal | Peer-group `HUBS` con los dos hubs nombrados por su dirección. `timers connect 5`: la sucursal intenta reabrir la sesión cada 5 segundos |
| `network 10.x.0.0/24` | La LAN que anuncia el sitio |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `192.0.2.10`, `198.51.100.2`, `203.0.113.10` | Las direcciones de WAN del hub A, de la sucursal y del hub B | Son el underlay: los túneles necesitan ruta entre ellas |
| `192.0.2.0/24` y vecinos en `UNDERLAY` | Sus prefijos de WAN | Todo lo que está en esa lista se rechaza desde dentro de los túneles |
| `10.0.0.0/8`, `10.255.0.0/16` | El espacio de sus LAN y el de las subredes de los túneles | `upto /24` acepta LAN hasta /24 |
| `timers connect 5` | Manténgalo   | Solo la sucursal abre la sesión, y sin eso un hub que vuelve espera dos minutos por las sucursales |
| `mtu 1476`, `tcp-mss 1436` | Manténgalos en GRE sobre Ethernet | 1500 menos los 24 bytes del GRE |


:::warning
**Una sucursal de otro fabricante solo puede anunciar su LAN.** Si anuncia la WAN, las subredes de los túneles o una ruta por defecto, el `OVERLAY-IN` de los hubs la descarta, y eso es lo que se quiere.

:::


:::info
**De sucursal a sucursal se pasa por el hub.** No hay túnel entre sucursales: el tráfico sube al hub y baja a la otra. El hub necesita capacidad para eso.

:::

# Cómo aplicar


1. Entre en `configure` y pegue el bloque de cada equipo en el suyo. El BGP y la política van como la VTY los conoce, y la verificación definitiva es el `commit check`.
2. Ejecute `commit check`, después `commit`. Con acceso remoto, use `commit confirmed 5`.
3. Ejecute `save` en cada equipo.

# Cómo saber si salió bien

```
prisma> show interface terse
prisma> show bgp summary
```

* `show interface terse` muestra `tun0` y `tun1` `up`, con las direcciones de los túneles.
* Cada sesión BGP con los hubs aparece establecida, y el BFD está arriba en cada una.


:::success
Tumbar el túnel del hub A mueve el tráfico de la sucursal al hub B en menos de un segundo, y la vuelta del hub A le devuelve el tráfico.

:::

# Ver también

* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — el diseño, la política y lo que cuesta cada falla
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — las líneas del túnel
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos y políticas
