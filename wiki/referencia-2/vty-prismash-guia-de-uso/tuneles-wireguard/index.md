# Túneles WireGuard

Esta página muestra cómo configurar un túnel WireGuard en el equipo, para unir dos equipos, o el equipo y un servidor Linux, un router de otro fabricante o una sucursal detrás de NAT, por un túnel cifrado y correr BGP dentro de él.


:::info
**En pocas palabras:** un túnel WireGuard es una interfaz `tun<n>` con `tunnel mode wireguard`. Cada extremo tiene una clave privada y le entrega la clave pública al otro lado. Es un par por túnel, y las claves privadas nunca aparecen en pantalla.

:::

Direcciones, VRF, MTU, MSS y enrutamiento funcionan como en un túnel GRE o IPIP (vea [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat)). Estas páginas tratan de lo que es distinto.

**Clave privada y clave pública**: WireGuard usa un par de claves por extremo. La privada queda solo en este equipo; la pública es la que usted le entrega al otro lado.

# Un túnel, de principio a fin

```
configure
 interface tun0
  tunnel mode wireguard
  tunnel source 192.0.2.1
  tunnel destination 192.0.2.2
  tunnel wireguard private-key generate
  tunnel wireguard peer-public-key 3p7bfXt9wbTTW2HC7OQ1Nz+DQ8hbeGdNrfx+FG+IK08=
  tunnel wireguard keepalive 10
  ipv4 address 10.255.0.1/30
  mtu 1420
  exit
 commit
```

`private-key generate` crea la clave de este extremo en el propio equipo y muestra la clave **pública**, la que se entrega al otro lado:

```
  tun0: a private key was generated, never shown.
  Give the peer this end's public key:
    hSDwCYkwp1R0i33ctD73Wg2/Og0mOBr066SpjqqbTmo=
```

Del otro lado el túnel es el espejo: su propia clave, la clave pública de este equipo en `peer-public-key` y `tunnel destination 192.0.2.1`.

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [WireGuard: las líneas del túnel y las claves](/s/wiki-es/doc/wireguard-las-lineas-del-tunel-y-las-claves-5gAAi73I7i) | Cada línea `tunnel wireguard`, los valores por defecto y cómo se crean y guardan las claves |
| [WireGuard: NAT, DHCP, enrutamiento y MTU](/s/wiki-es/doc/wireguard-nat-dhcp-enrutamiento-y-mtu-uNFzwcgvIh) | Túnel detrás de NAT, origen por DHCP, BGP y OSPF por dentro, y la MTU correcta |
| [WireGuard: pantallas, monitoreo y rechazos](/s/wiki-es/doc/wireguard-pantallas-monitoreo-y-rechazos-hpqdAy8WnA) | `show tunnel`, SNMP, API y lo que rechaza el `commit check` |

# Ver también

* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat): la interfaz de túnel, las tablas, MTU y MSS
* [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc): el túnel IKEv2, para pares de otros fabricantes
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): el vecino
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg): direcciones, VRF, MTU y el resto del bloque
