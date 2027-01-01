# Hub y sucursales: fallas, OSPF y cómo verificar

Esta página muestra cuánto tráfico cuesta una falla de túnel o de hub en este diseño, cuándo sirve OSPF sobre un túnel y qué mirar para confirmar que todo está arriba.


:::info
**En pocas palabras:** con BFD, la pérdida de un túnel o de un hub cuesta alrededor de un segundo de tráfico. Sin BFD, dura hasta el hold time de BGP. Sobre WireGuard, use eBGP, no OSPF.

:::

# Lo que cuesta una falla

Medido en laboratorio con la configuración de estas páginas, BFD por defecto (300 ms, tres perdidos: 900 ms) y un ping cada 10 ms entre las LANs de las dos sucursales:

| Falla | Qué pasa | Tráfico perdido |
|-------|----------|-----------------|
| Un túnel, de la sucursal 1 al hub A, cortado | BFD tira la sesión en los dos extremos; la sucursal 1 pasa al hub B, y el hub A retira la LAN de la sucursal 1 de la sucursal 2, que también pasa al hub B | 0,8 a 1 s       |
| Hub A muerto | BFD tira las sesiones de las dos sucursales con él; las dos pasan al hub B | 0,9 a 1 s       |

Sin BFD, la misma falla dura hasta el hold time de BGP: 9 segundos con `timers 3 9` y 3 minutos por defecto. Cuando el hub A vuelve, las sucursales vuelven a él solas.

# OSPF sobre un túnel

| Túnel | OSPF |
|-------|------|
| GRE, IPIP e IPsec | soportado, punto a punto |
| WireGuard | **no soportado** como red común: el túnel no lleva los hellos multicast de OSPF, y la adyacencia solo se forma con `point-to-multipoint non-broadcast` y un `neighbor` configurado. Use eBGP, como en estas páginas |

# Cómo saber si salió bien

* `show bgp summary` en un hub: cada sucursal con `*` (aceptada del rango), Established, y la última línea `* accepted from a listen range: <n> of at most <limite>`.
* `show bfd peers` en todo equipo: cada sesión `up`.
* `show route` en una sucursal: las LANs de las otras sucursales por el túnel del hub A, y **ninguna** ruta por defecto ni prefijo de WAN por un túnel.
* `show policy OVERLAY-IN` en un hub: los términos `underlay` y `tunnels` contando lo que descartaron de una sucursal que anuncia de más.
* `ping` desde la LAN de una sucursal hacia la de otra.

# Ver también

* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun): la visión general
* [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3): sacar el tráfico de un camino que está vivo, pero malo
