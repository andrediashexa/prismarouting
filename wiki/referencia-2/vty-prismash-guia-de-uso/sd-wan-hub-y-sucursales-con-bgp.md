# SD-WAN: hub y sucursales con BGP

Cómo unir una casa matriz y sus sucursales por túneles con eBGP y BFD, con dos hubs, de modo que una sucursal llegue a otra a través del hub, la pérdida de un túnel o de un hub mueva el tráfico en menos de un segundo, y nada pase entre la red de dentro de los túneles y la red de los proveedores, de fuera de ellos. Para quien diseña y configura el hub y las sucursales; las sucursales pueden ser equipos Prisma o routers de otro fabricante.


:::info
Esta página supone que los túneles existen. Cómo se hace un túnel está en las páginas *Túneles GRE e IPIP* y *Túneles WireGuard*; los comandos de BGP, uno por uno, están en *Configuración de BGP*.

:::

## El diseño

```mermaid
flowchart TB
    ISP["Proveedor"] --- HA
    HA["Hub A - principal<br/>AS 4200000001"]
    HB["Hub B - respaldo<br/>AS 4200000002"]
    B1["Sucursal 1<br/>AS 4200000011"]
    B2["Sucursal 2, otro fabricante<br/>AS 4200000012"]
    B1 ==>|"túnel, eBGP + BFD"| HA
    B1 ==> HB
    B2 ==>|"túnel, eBGP + BFD"| HA
    B2 ==> HB
```

* **Un AS privado por sitio**, del rango 4200000000-4294967294 (RFC 6996), y **eBGP** en cada túnel. Todo fabricante lo habla, funciona sobre cualquier túnel porque es unicast, y el propio AS path impide bucles a través de los hubs.
* **BFD en cada sesión**, para que un camino muerto se detecte en menos de un segundo, y no al final del hold time de BGP.
* **El hub no nombra ninguna sucursal.** Acepta toda sesión que venga de las direcciones de los túneles, por un *rango de escucha*; agregar una sucursal solo toca la sucursal.
* **El hub A es el principal**: el hub B anuncia con su AS repetido una vez (*prepend*), así los dos sentidos prefieren el hub A, y el hub B solo lleva tráfico cuando el hub A no puede.

El ejemplo de abajo usa estas direcciones:

| Sitio | AS  | LAN | Direcciones de los túneles |
|-------|-----|-----|----------------------------|
| Hub A | 4200000001 | 10\.1.0.0/24 | 10\.255.1.0/24, un /30 por sucursal (el hub es `.1`, `.5`, ...) |
| Hub B | 4200000002 | 10\.2.0.0/24 | 10\.255.2.0/24, de la misma forma |
| Sucursal 1 | 4200000011 | 10\.11.0.0/24 | 10\.255.1.2 hacia el hub A, 10.255.2.2 hacia el hub B |
| Sucursal 2 | 4200000012 | 10\.12.0.0/24 | 10\.255.1.6 hacia el hub A, 10.255.2.6 hacia el hub B |

## 1. La política que separa el dentro y el fuera

El **overlay** es lo que va dentro de los túneles: las LANs de los sitios. El **underlay** es lo que está fuera: las direcciones de WAN, la ruta por defecto del proveedor, internet. Ninguno de los dos puede llegar al otro. Una ruta hacia el propio extremo remoto de un túnel aprendida por el túnel hace que el túnel enrute hacia sí mismo; una ruta por defecto aprendida de una sucursal arrastra el tráfico de internet del hub hacia un túnel.

Escriba la misma política en cada equipo Prisma:

```
configure
 policy-options
  as-path LOCAL ^$
  prefix-list UNDERLAY
   0.0.0.0/0
   192.0.2.0/24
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
  policy-statement UNDERLAY-IN
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action accept
   exit
  policy-statement UNDERLAY-OUT
   term overlay
    from route-filter 10.0.0.0/8 orlonger
    then reject
    exit
   default-action reject
   exit
  exit
 commit
```

| Política | Aplicada | Qué garantiza |
|----------|----------|---------------|
| `OVERLAY-IN` | en las sesiones de los túneles, a la entrada | de un túnel, solo las LANs de los sitios: nunca una ruta por defecto, un prefijo de WAN ni una subred de túnel |
| `OVERLAY-OUT` | en las sesiones de los túneles, a la salida | hacia un túnel, el mismo conjunto y nada más |
| `UNDERLAY-IN` | en la sesión del proveedor, a la entrada | nada del espacio del overlay se toma de fuera |
| `UNDERLAY-OUT` | en la sesión del proveedor, a la salida | ningún prefijo del overlay se anuncia al proveedor |

`default-action reject` es lo que hace de esto una garantía, y no una lista de las fugas que alguien recordó: un prefijo que nadie previó se descarta. Cambie `192.0.2.0/24` por sus prefijos de WAN y `10.0.0.0/8` por el espacio de su overlay; un hub que anuncia un prefijo público propio agrega al `UNDERLAY-OUT` un término que acepta exactamente ese.

Dos términos cambian según el sitio:

* **En una sucursal**, el término `lans` de `OVERLAY-OUT` lleva también `from as-path LOCAL`: la sucursal anuncia solo lo que origina (`^$` es un AS path vacío). Sin esto, una sucursal pasa las rutas de un hub al otro y se vuelve un camino entre los hubs - el camino por donde un túnel roto mandaría el tráfico.
* **En el hub B**, el término `lans` de `OVERLAY-OUT` lleva también `set as-path-prepend 4200000002`: es lo que lo hace respaldo.


:::info
Donde la WAN está en una VRF propia (`tunnel underlay vrf`), las dos tablas ya están separadas y la política es una segunda guarda. Donde no puede estar - un túnel WireGuard no tiene VRF de underlay, y un hub con sesión BGP con el proveedor en la tabla principal - **la política es la única guarda**. Escríbala en cada equipo de todos modos.

:::

## 2. El hub

```
configure
 router bgp 4200000001
  bgp router-id 10.1.0.1
  neighbor SPOKES peer-group
  neighbor SPOKES remote-as external
  neighbor SPOKES bfd
  neighbor SPOKES timers 3 9
  bgp listen range 10.255.1.0/24 peer-group SPOKES
  bgp listen limit 10
  neighbor 192.0.2.254 remote-as 64500
  address-family ipv4 unicast
   network 10.1.0.0/24
   neighbor SPOKES maximum-prefix 100
   neighbor SPOKES import OVERLAY-IN
   neighbor SPOKES export OVERLAY-OUT
   neighbor 192.0.2.254 maximum-prefix 1000
   neighbor 192.0.2.254 import UNDERLAY-IN
   neighbor 192.0.2.254 export UNDERLAY-OUT
   exit-address-family
  exit
 commit
```

* `bgp listen range` acepta la sesión de cualquier dirección del prefijo de los túneles, como miembro de `SPOKES`; `remote-as external` acepta el AS que anuncie la sucursal.
* `bgp listen limit` es el máximo de sucursales que el hub mantiene a la vez (100 si no se dice); la siguiente se rechaza.
* `192.0.2.254` es el proveedor; deje esas líneas fuera en un hub que no lo tenga.

El hub B es igual, con su AS, su LAN, su rango y su política.

## 3. Una sucursal Prisma

```
configure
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
 commit
```

`timers connect 5` importa aquí: solo la sucursal abre la sesión, y sin él un hub que vuelve espera dos minutos a sus sucursales.

## 4. Una sucursal de otro fabricante

Necesita lo mismo que una sucursal Prisma, en sus propias palabras:

* eBGP con la dirección de túnel de cada hub, con su AS privado;
* BFD en cada sesión;
* un reintento de conexión corto (5 segundos);
* anunciar **solo su LAN**.

Si anuncia más - su WAN, las subredes de los túneles, una ruta por defecto - el `OVERLAY-IN` de los hubs lo descarta. Esto se midió: una sucursal anunciando todas sus redes conectadas y una ruta por defecto a los dos hubs, y ningún hub ni otra sucursal tomó nada de eso.

## Por qué de sucursal a sucursal se pasa por el hub, y qué necesita

La LAN de una sucursal llega a las otras porque el hub la reenvía: la aprendió por eBGP y la entrega a cada otra sucursal con **él mismo como siguiente salto** - cada túnel es una subred propia, así que es lo que eBGP hace sin pedírselo. `next-hop-self` no hace falta con un AS por sitio.

Si las sucursales comparten **un solo AS**, cada una descarta las rutas de las otras como bucle. Entonces el hub necesita `neighbor SPOKES as-override` en la familia de direcciones, o cada sucursal `allowas-in 1`. Un AS por sitio evita las dos cosas.

## Lo que cuesta una falla

Medido en laboratorio con la configuración de arriba, BFD por defecto (300 ms, tres perdidos: 900 ms) y un ping cada 10 ms entre las LANs de las dos sucursales:

| Falla | Qué pasa | Tráfico perdido |
|-------|----------|-----------------|
| Un túnel, de la sucursal 1 al hub A, cortado | BFD tira la sesión en los dos extremos; la sucursal 1 pasa al hub B, y el hub A retira la LAN de la sucursal 1 de la sucursal 2, que también pasa al hub B | 0,8 a 1 s       |
| Hub A muerto | BFD tira las sesiones de las dos sucursales con él; las dos pasan al hub B | 0,9 a 1 s       |

Sin BFD la misma falla dura hasta el hold time de BGP, 9 segundos con `timers 3 9` y 3 minutos por defecto. Cuando el hub A vuelve, las sucursales vuelven a él solas.

## OSPF sobre un túnel

Soportado sobre túneles GRE, IPIP e IPsec, punto a punto. **Sobre WireGuard no está soportado** como red común: un túnel WireGuard no lleva los hellos multicast de OSPF, y la adyacencia solo se forma con `point-to-multipoint non-broadcast` y un `neighbor` configurado. Use eBGP, como arriba.

# Cómo verificar

* `show bgp summary` en un hub: cada sucursal con `*` (aceptada del rango), Established, y la última línea `* accepted from a listen range: <n> of at most <límite>`;
* `show bfd peers` en cada equipo: cada sesión `up`;
* `show route` en una sucursal: las LANs de las otras sucursales por el túnel del hub A, y **ninguna** ruta por defecto ni prefijo de WAN por un túnel;
* `show policy OVERLAY-IN` en un hub: los términos `underlay` y `tunnels` contando lo que descartaron de una sucursal que anuncia de más;
* `ping` de la LAN de una sucursal a la de otra.

# Vea también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — rangos de escucha, peer groups y cada sentencia de vecino
* [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — todo lo que acepta una política
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) — los túneles y la VRF de underlay
* [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0) — el túnel cifrado
* [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc) — el túnel para un router de otro fabricante
* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) — medir la pérdida, la latencia y el jitter de cada túnel y sacar el tráfico de un camino malo
