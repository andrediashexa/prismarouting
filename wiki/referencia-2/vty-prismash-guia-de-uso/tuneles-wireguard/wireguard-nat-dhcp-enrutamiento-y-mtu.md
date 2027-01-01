# WireGuard: NAT, DHCP, enrutamiento y MTU

Esta página muestra cómo mantener estable un túnel WireGuard detrás de NAT o con dirección por DHCP, cómo correr BGP y OSPF dentro de él y qué MTU usar.


:::info
**En pocas palabras:** el lado detrás del NAT tiene `tunnel destination` y `keepalive`. Las direcciones del túnel son /30 o /31. BGP funciona directamente; OSPF necesita `non-broadcast`. `mtu 1420` en una WAN de 1500.

:::

# Detrás de NAT

| Lado | Qué configurar |
|------|----------------|
| detrás del NAT | `tunnel destination` y `keepalive` |
| con dirección pública | puede dejar fuera `tunnel destination`: aprende la dirección y el puerto del NAT en el primer handshake |


:::info
**Detrás de NAT, es el keepalive lo que mantiene el túnel alcanzable.** Un NAT olvida un flujo inactivo después de su tiempo límite de UDP, y a partir de ahí el lado de fuera ya no alcanza el de dentro. Medido en laboratorio, con un NAT de 20 segundos de tiempo límite y el túnel inactivo durante 45 segundos: con `keepalive 10` en el lado detrás del NAT, pasaron 5 de 5 pings; sin keepalive, 0 de 5. Use un keepalive menor que el tiempo límite del NAT; 25 segundos es el valor habitual.

:::

# Origen por DHCP

Con `tunnel source <interface>`, el origen es la dirección que tenga esa interfaz, y el túnel sigue a una concesión DHCP que cambia de dirección:

* el equipo rehace el túnel desde la dirección nueva;
* el otro extremo aprende la dirección en el handshake siguiente, sin que nadie lo toque.

Medido en laboratorio: el tráfico volvió 5 segundos después de que cambió la dirección. Es el modo indicado para el enlace de una sucursal cuya dirección cambia.

# Enrutamiento dentro de él

BGP corre en un túnel WireGuard como en cualquier interfaz:

```
router bgp 4200000001
 neighbor 10.255.0.2 remote-as external
 exit
```

| Regla | Por qué |
|-------|---------|
| **Las direcciones del túnel son** `**/30**` **o** `**/31**` (`/126` o `/127` en IPv6) | el equipo alcanza al par por la otra dirección de esa subred; el `commit check` rechaza cualquier otro tamaño |
| **Los hellos comunes de OSPF no atraviesan WireGuard** | van a una dirección multicast, que el túnel no lleva. OSPF funciona con `ip ospf network non-broadcast` en el túnel y un `neighbor` en `router ospf`; el `commit check` avisa cuando eso falta. BGP no necesita nada |
| `**tunnel underlay vrf**` **se rechaza** | el túnel WireGuard envía y recibe en la tabla principal, así que su WAN tiene que estar en la tabla principal |

Medido en laboratorio: eBGP entre dos equipos y entre un equipo y un servidor Linux detrás de NAT, las rutas en la tabla de reenvío y tráfico entre las redes de cada lado. Y de nuevo, igual, después de `save`, con los dos equipos reiniciados y la configuración guardada cargada, con las mismas claves públicas.

# MTU

La **MTU** es el tamaño máximo de paquete que pasa sin fragmentarse. WireGuard suma 60 bytes a cada paquete sobre IPv4 (80 sobre IPv6). `mtu 1420` en una WAN de 1500 bytes hace que los paquetes llenos quepan sin fragmentar.

# Próximo paso

[WireGuard: pantallas, monitoreo y rechazos](/s/wiki-es/doc/wireguard-pantallas-monitoreo-y-rechazos-hpqdAy8WnA)
