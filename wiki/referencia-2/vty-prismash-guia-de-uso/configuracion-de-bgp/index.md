# Configuración de BGP

Esta página es la puerta de entrada al BGP en `prismash`: vecinos, peer groups, familias de direcciones y lo que el equipo rechaza antes de enviarlo al enrutamiento. Es para quien está levantando un tránsito, un peering o anunciando los prefijos públicos del CGNAT.


:::info
**En pocas palabras:** `remote-as` crea la sesión; `activate`, dentro de la familia de direcciones, hace que la sesión transporte rutas; `network` anuncia su prefijo. El equipo verifica la forma de lo que usted escribe y advierte lo que el enrutamiento aceptaría en silencio y dejaría la sesión muda.

:::

# Los términos de esta página

* **BGP** es el protocolo con el que su red intercambia rutas con otras redes (tránsito, IX, clientes). Cada red es un **AS**, identificado por un número.
* **Vecino** (`neighbor`) es el router del otro lado de una sesión BGP.
* **Familia de direcciones** (`address-family`) separa lo que transporta la sesión: IPv4 unicast o IPv6 unicast.
* **eBGP** es la sesión con otro AS; **iBGP**, con un router de su propio AS.

# Entrar en BGP

```
prisma> configure
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000]
```

`?` o TAB listan lo que vale allí dentro. Dentro de una familia de direcciones, listan otro conjunto: son gramáticas diferentes, porque la misma palabra significa cosas diferentes en los dos lugares.

# Una sesión de principio a fin

```
router bgp 65000
 bgp router-id 10.0.0.1
 neighbor 200.150.0.2 remote-as 65001
 neighbor 200.150.0.2 description transito-primario
 address-family ipv4 unicast
  neighbor 200.150.0.2 activate
  network 200.150.8.0/22
 exit-address-family
 exit
```


1. `bgp router-id 10.0.0.1`: el identificador de este equipo en BGP.
2. `neighbor 200.150.0.2 remote-as 65001`: **crea la sesión**. Sin él, FRR (el software de enrutamiento del equipo) rechaza cualquier otra sentencia de ese vecino, y el equipo la rechaza antes, indicando qué vecino falta.
3. `description`: para qué sirve la sesión, para quien la lea después.
4. `address-family ipv4 unicast` + `activate`: hace que la sesión **transporte** IPv4. Una sesión que levanta y no transporta nada es una sesión Established y muda.
5. `network 200.150.8.0/22`: el prefijo que anuncia este equipo. Solo se anuncia si está en la tabla de rutas.


:::warning
Una sesión **eBGP** sin `maximum-prefix` hace que el `commit` advierta: un vecino que filtra la tabla completa llena el equipo. Vea [BGP: aviso de sesión eBGP sin maximum-prefix](/s/wiki-es/doc/bgp-aviso-de-sesion-ebgp-sin-maximum-prefix-acsorowMqV).

:::

# La contraseña

`neighbor <dirección> password <contraseña>` es el secreto en sí, no un hash de él, y abre la sesión **en el otro router** también. Por eso no se vuelve a imprimir:

```
 neighbor 200.150.0.2 password <set, not shown>
```

* Vale tanto en `show running-config` como en `show this` dentro del bloque.
* Esto es solo la visualización: la configuración guardada y las revisiones de rollback guardan el valor real; de lo contrario, un rollback no podría restaurar la sesión. Por eso esos archivos no son legibles por cualquiera.

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [BGP: comandos de router bgp y del vecino](/s/wiki-es/doc/bgp-comandos-de-router-bgp-y-del-vecino-PR6yT0WY7i) | Todo lo que entienden `router bgp`, la familia de direcciones y un vecino |
| [BGP: sesión sin dirección en el enlace (unnumbered)](/s/wiki-es/doc/bgp-sesion-sin-direccion-en-el-enlace-unnumbered-Gj85CuKaon) | Levantar la sesión por la interfaz, sin un /30 |
| [BGP: peer groups y rangos de escucha](/s/wiki-es/doc/bgp-peer-groups-y-rangos-de-escucha-MZxpTPjyni) | Agrupar vecinos, quitar un vecino y aceptar sesiones de un rango |
| [BGP en una VRF](/s/wiki-es/doc/bgp-en-una-vrf-m7Kwl1h0hO) | El BGP propio de una VRF de cliente |
| [BGP: política de enrutamiento, rechazos y avisos](/s/wiki-es/doc/bgp-politica-de-enrutamiento-rechazos-y-avisos-ddsvXo8jKD) | `policy-options` en BGP, route-maps, lo que se rechaza y lo que se advierte |
| [BGP: validación de origen (RPKI) y operar la sesión](/s/wiki-es/doc/bgp-validacion-de-origen-rpki-y-operar-la-sesion-hKd8B2WxC8) | RPKI y los comandos para operar una sesión |

# Cómo saber si salió bien

| Comando | Qué muestra |
|---------|-------------|
| `show running-config` | La estrofa BGP tal como el equipo la lee de vuelta, con la contraseña omitida. |
| `show this` | Dentro del bloque, solo lo que está en ese nivel. |
| `show bgp summary` | Las sesiones y cuántos prefijos trajo cada una. |
| `show route` | Lo que **reenvía**. Una ruta que BGP aprendió y no está allí no mueve ningún paquete. |

# Ver también

* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — prefix-lists, políticas y el prefijo público de un pool
* [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) — todo lo que acepta `policy-options`, y dónde se aplica una política
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo se aplica y se deshace un cambio
* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) — un diseño completo con rangos de escucha, BFD, dos hubs y la política que separa el overlay
