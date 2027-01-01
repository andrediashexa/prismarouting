# Hub y sucursales: configurar el hub y las sucursales

Esta página trae el BGP del hub, el de una sucursal Prisma y lo que necesita tener una sucursal de otro fabricante. Úsela después de escribir la política en todos los equipos.


:::info
**En pocas palabras:** el hub acepta las sucursales por un rango de escucha, sin nombrar ninguna. Cada sucursal nombra los dos hubs. Un AS por sitio hace que el hub pase las rutas de una sucursal a la otra sin nada más.

:::

# El hub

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

| Línea | Qué hace |
|-------|----------|
| `bgp listen range` | acepta la sesión de cualquier dirección del prefijo de los túneles, como miembro de `SPOKES` |
| `remote-as external` | acepta el AS que anuncie la sucursal |
| `bgp listen limit` | el máximo de sucursales que el hub sostiene al mismo tiempo (100 cuando no se indica); la siguiente se rechaza |
| `192.0.2.254` | es el proveedor; deje esas líneas fuera en un hub que no lo tiene |

El hub B es igual, con su AS, su LAN, su rango y su política.

# Una sucursal Prisma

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

`timers connect 5` importa aquí: solo la sucursal abre la sesión, y sin él un hub que vuelve espera dos minutos a las sucursales.

# Una sucursal de otro fabricante

Necesita lo mismo que una sucursal Prisma, en sus propias palabras:

* eBGP con la dirección de túnel de cada hub, con su AS privado;
* BFD en cada sesión;
* un reintento de conexión corto (5 segundos);
* anunciar **solo su LAN**.

Si anuncia más (la WAN, las subredes de los túneles, una ruta por defecto), el `OVERLAY-IN` de los hubs lo descarta. Esto se midió: una sucursal anunciando todas sus redes conectadas y una ruta por defecto a los dos hubs, y ningún hub ni otra sucursal tomó nada de eso.

# Por qué de sucursal a sucursal se pasa por el hub

La LAN de una sucursal llega a las otras porque el hub la reenvía. La aprendió por eBGP y la entrega a cada otra sucursal con **él mismo como siguiente salto**: cada túnel es una subred propia, así que es lo que eBGP hace sin pedírselo. `next-hop-self` no hace falta con un AS por sitio.


:::info
Si las sucursales comparten **un solo AS**, cada una descarta las rutas de las otras como bucle. Entonces el hub necesita `neighbor SPOKES as-override` en la familia de direcciones, o cada sucursal `allowas-in 1`. Un AS por sitio evita las dos cosas.

:::

# Próximo paso

[Hub y sucursales: fallas, OSPF y cómo verificar](/s/wiki-es/doc/hub-y-sucursales-fallas-ospf-y-como-verificar-86QTCkeB4c)
