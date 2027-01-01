# PPPoE: IPv6 en las sesiones

Esta página explica cómo habilitar IPv6 en las sesiones PPPoE y de dónde vienen los dos prefijos que recibe cada suscriptor.


:::info
**En pocas palabras:** cada sesión recibe un /64 para la WAN (por RA) y un prefijo delegado para la LAN del cliente (por DHCPv6). Los dos vienen del RADIUS, cuando este los envía, o de los pools del equipo. El IPv6 se enruta, no pasa por el CGNAT.

:::

# Un ejemplo comentado

```
prisma# [edit pppoe] ipv6 prefix-pool 2001:db8:100::/40
prisma# [edit pppoe] ipv6 delegated-pool 2001:db8:200::/36 length 56
prisma# [edit pppoe] ipv6 dns 2001:4860:4860::8888
```


1. `ipv6 prefix-pool`: cada sesión recibe un /64 de `2001:db8:100::/40` como WAN.
2. `ipv6 delegated-pool ... length 56`: cada sesión recibe un /56 de `2001:db8:200::/36` para la LAN.
3. `ipv6 dns`: el resolvedor entregado al CPE.

# Los dos prefijos

Sin ninguna declaración `ipv6`, la sesión sigue siendo solo IPv4: el CPE que pide IPv6 recibe un rechazo. Con ellas, cada sesión negocia el IPv6CP (la parte del PPP que habilita el IPv6) y recibe dos prefijos:

| Prefijo | Para qué | Cómo llega al CPE | De dónde viene |
|---------|----------|-------------------|----------------|
| **WAN**, un /64 | La dirección del propio CPE | Router Advertisement: el CPE arma su propia dirección en él (SLAAC) | `Framed-IPv6-Prefix` del RADIUS, cuando este lo envía; si no, el `ipv6 prefix-pool` |
| **Delegado** | La LAN del cliente | DHCPv6, cuando el CPE lo pide (prefix delegation) | `Delegated-IPv6-Prefix` del RADIUS, cuando este lo envía; si no, el `ipv6 delegated-pool` |

Las declaraciones están en [PPPoE: las declaraciones del bloque pppoe](/s/wiki-es/doc/pppoe-las-declaraciones-del-bloque-pppoe-ECtxMf9osv). Con `ipv6 enable`, sin pool, los prefijos vienen solo del RADIUS.

# Cómo circula el tráfico IPv6

* El equipo es `fe80::1` en toda sesión: el router predeterminado del CPE es él.
* Los dos prefijos se enrutan en el dataplane hacia la sesión. El tráfico IPv6 del suscriptor se enruta, no lo traduce el CGNAT.
* El límite de ancho de banda de la sesión vale también para IPv6, en el mismo balde que IPv4: un plan de 20 Mbit/s es 20 Mbit/s sumando ambos.
* El `tcp-mss` del bloque `pppoe` vale en IPv6 con 20 bytes menos.

# Lo que recibe el RADIUS

* En el Accounting-Start: el `Framed-IPv6-Prefix` y el `Framed-Interface-Id`.
* En una actualización intermedia, enviada en el momento en que se delega el prefijo: el `Delegated-IPv6-Prefix`.

# Cómo saber si salió bien

En `show pppoe sessions`, la sesión con IPv6 tiene debajo una línea `ipv6` con el prefijo de la WAN y una `delegated` con el prefijo delegado.

# Ver también

* [PPPoE: límite de banda, IPv6 y CoA](/s/wiki-es/doc/pppoe-limite-de-banda-ipv6-y-coa-FrZB6QdGWk) — la página que reúne este tema
* [PPPoE: quién tenía esta dirección (historial de sesiones)](/s/wiki-es/doc/pppoe-quien-tenia-esta-direccion-historial-de-sesiones-gA0cIT4yMR) — el historial también responde por dirección IPv6
