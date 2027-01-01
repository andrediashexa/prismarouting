# Túneles GRE e IPIP

Esta página muestra cómo configurar un túnel GRE o IPIP en el equipo y qué hace cada una de sus líneas. Es para quien va a unir dos equipos, o el equipo y un router de otro fabricante, por un túnel y correr BGP u OSPF dentro de él.


:::info
**En pocas palabras:** un túnel es una interfaz `tun<n>` con tres líneas obligatorias: `tunnel mode`, `tunnel source` y `tunnel destination`. El resto es igual que en cualquier interfaz. GRE e IPIP no cifran nada.

:::


:::warning
**GRE e IPIP no cifran nada.** Lo que pasa por el túnel atraviesa la red de abajo en claro. En un circuito privado (MPLS, una fibra propia) ese es el diseño; por internet, quien esté en el camino lee y altera el tráfico. El equipo dice `NOT ENCRYPTED` en toda pantalla que muestra uno de estos túneles. Para un túnel cifrado, `tunnel mode wireguard` tiene página propia, [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0); `tunnel mode ipsec`, y el GRE protegido por IPsec, también: [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc).

:::

Un **túnel** es un enlace virtual: cada paquete recibe un encabezado extra con la dirección de los dos extremos y atraviesa la red de abajo como si fuera un cable directo entre ellos. **GRE** e **IPIP** son dos formatos de ese encabezado.

# Un túnel, de principio a fin

Un túnel es una interfaz `tun<n>`, de `tun0` a `tun1023`. Nace cuando se nombra, como un loopback o un bundle, y se quita con `no interface tun<n>`:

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

Aquí la WAN (`enp1s0`) está en la tabla 10, y el túnel usa esa tabla para los paquetes de fuera. La dirección del propio túnel, y las rutas que pasan por él, quedan en la tabla principal.

# Las líneas del túnel

Solo un `tun<n>` acepta estas líneas; en un puerto se rechazan.

| Comando | Qué hace | Por defecto |
|---------|----------|-------------|
| `tunnel mode gre\|ipip` | el tipo de túnel: GRE (RFC 2784) o IP dentro de IP (RFC 2003) | ninguno; obligatorio |
| `tunnel source <dirección\|interface>` | el extremo de este equipo, la dirección de origen de los paquetes de fuera. Con el nombre de una interfaz, el origen es la dirección que tenga. | ninguna; obligatoria |
| `tunnel destination <dirección>` | el otro extremo | ninguna; obligatoria, de la misma familia que el origen |
| `tunnel underlay vrf <id>` | la tabla por donde se enrutan los paquetes de fuera | `0`, la tabla principal |
| `no tunnel mode`, `no tunnel source`, `no tunnel destination`, `no tunnel underlay` | quita la línea |             |

El resto del bloque es el de cualquier interfaz, y significa lo mismo: `ipv4 address` e `ipv6 address` (se pueden repetir), `vrf <id>` (la tabla donde quedan las direcciones del túnel y lo que pasa por dentro de él), `mtu`, `shutdown`, `description`, `urpf`, y el OSPF de la interfaz (`ip ospf ...`).


:::warning
**Cambiar el tipo, uno de los extremos o la tabla de abajo rehace el túnel** en el mismo `commit`: se borra y se crea de nuevo, y vuelve con las direcciones, la MTU, el MSS y la VRF que tenía. Las sesiones que pasan por él caen por un instante.

:::

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [GRE e IPIP: el origen que sigue a una interfaz](/s/wiki-es/doc/gre-e-ipip-el-origen-que-sigue-a-una-interfaz-pwLC51R2BO) | Túnel en un enlace con dirección por DHCP, y lo que necesita el otro extremo |
| [GRE e IPIP: tablas, MTU y MSS](/s/wiki-es/doc/gre-e-ipip-tablas-mtu-y-mss-2eqIciw4wI) | La tabla de abajo y la de arriba, y el tamaño de paquete correcto |
| [GRE e IPIP: enrutamiento, CGNAT, pantallas y rechazos](/s/wiki-es/doc/gre-e-ipip-enrutamiento-cgnat-pantallas-y-rechazos-qXKOlAtrcc) | BGP, OSPF y BFD por dentro, el cuidado con CGNAT, `show tunnel` y el `commit check` |

# Ver también

* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg): direcciones, VRF, MTU y el resto del bloque
* [Multi-tenant con VRF](/s/wiki-es/doc/multi-tenant-con-vrf-VtS5k4vFue): tablas separadas en el mismo equipo
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): el vecino y el BFD
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): el `bypass destination`
