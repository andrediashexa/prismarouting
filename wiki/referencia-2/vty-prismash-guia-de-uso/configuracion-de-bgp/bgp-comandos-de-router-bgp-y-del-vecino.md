# BGP: comandos de router bgp y del vecino

Esta página es la lista de consulta de lo que `prismash` **verifica** en BGP: el bloque `router bgp`, la familia de direcciones y cada vecino. Úsela para saber dónde va cada sentencia.


:::info
**En pocas palabras:** algunas sentencias van en `router bgp` (identidad, vecinos, temporizadores); otras, dentro de `address-family` (lo que cada sesión transporta y anuncia). Lo que no está en estas tablas también se pasa al enrutamiento, pero sale marcado con `<- not checked`.

:::

# Un ejemplo con los dos niveles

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

`bgp router-id` y `remote-as` van en `router bgp`; `activate` y `network` van en la familia de direcciones.

# El bloque `router bgp`

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `bgp router-id` | `<A.B.C.D>` | El identificador de este equipo en BGP. |
| `bgp log-neighbor-changes` |           | Registra todo cambio de estado de sesión. |
| `bgp graceful-shutdown` |           | Drena el tráfico antes de un mantenimiento (RFC 8326). Vea [BGP: clear y mantenimiento sin tirar el tráfico](/s/wiki-es/doc/bgp-clear-y-mantenimiento-sin-tirar-el-trafico-e3Ib6GBYaU). |
| `bgp default ipv4-unicast` |           | Activa IPv4 unicast en todo vecino sin necesidad de `activate`. |
| `bgp bestpath as-path multipath-relax` |           | Trata como iguales caminos de la misma longitud que vienen de AS diferentes. |
| `neighbor <vecino> ...` |           | Una sesión. Vea la tabla del vecino, abajo. |
| `address-family ipv4 unicast` o `ipv6 unicast` |           | Entra en la familia de direcciones. Se sale con `exit-address-family` o `exit`. |
| `network` | `<prefijo> [policy <política>]` | Un prefijo que origina este equipo. Solo se anuncia si está en la tabla de rutas. |
| `aggregate-address` | `<prefijo> [summary-only] [policy <política>] [suppress-policy <política>]` | Una ruta que resume las más específicas que cubre. |
| `table-policy` | `<política>` | Cuáles de las mejores rutas de BGP van a la tabla de reenvío. |
| `redistribute` | `connected`, `static`, `ospf` o `isis` | Inyecta en BGP rutas de otro origen. |

# La familia de direcciones

En el nivel de `address-family` valen `neighbor` (la lista por familia, abajo), `network`, `aggregate-address`, `table-policy`, `vrf-import`, `redistribute` y las salidas `exit-address-family` y `exit`.

Las formas con política, y el `vrf-import` entre VRFs, están en [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN).

# El vecino

| Comando | Argumento | Qué hace |
|---------|-----------|----------|
| `remote-as` | `<1-4294967295>`, `internal` o `external` | El AS del otro lado; esto es lo que crea la sesión. `internal` es su propio AS, `external` cualquier otro. |
| `description` | `<texto>` | Para qué sirve la sesión, para quien la lea después. |
| `password` | `<texto>` | Contraseña MD5 de la sesión. Nunca se vuelve a imprimir. |
| `update-source` | `<dirección>` o `<interfaz>` | Desde dónde sale la sesión. |
| `ebgp-multihop` | `<1-255>` | Saltos hasta un vecino que no está en una red conectada. |
| `timers` | `<keepalive> <hold>` | Temporizadores de la sesión. |
| `maximum-prefix` | `<n> [<pct>] [restart <min>]` | Tira la sesión por encima de ese número de prefijos. |
| `next-hop-self` |           | Anuncia este equipo como próximo salto. |
| `bfd`   | `[profile <nombre>]` | Sigue la sesión por BFD, para que la falla se detecte en milisegundos y no en minutos. Con `profile`, con los tiempos de ese perfil (vea [BFD](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3), sección BFD). |
| `shutdown` |           | Mantiene la sesión caída, conservando la configuración. |
| `peer-group` | `<nombre>` | Coloca el vecino en un peer group. |
| `capability extended-nexthop` |           | Rutas IPv4 sobre una sesión IPv6. Es lo que usa una sesión sin dirección en el enlace. |

## El vecino dentro de la familia de direcciones

Dentro de `address-family`, el mismo vecino entiende:

| Comando | Qué hace, o dónde ver más |
|---------|---------------------------|
| `activate` | Hace que la sesión transporte esta familia. |
| `route-map`, `prefix-list` | [BGP: route-maps y listas del enrutamiento](/s/wiki-es/doc/bgp-route-maps-y-listas-del-enrutamiento-oFQ4C01YCn) |
| `soft-reconfiguration inbound` | Guarda lo que el vecino envió antes de la política. Vea [BGP: leer la sesión cuando algo está mal](/s/wiki-es/doc/bgp-leer-la-sesion-cuando-algo-esta-mal-jTI3yg5x9R). |
| `remove-private-AS` | Quita los AS privados del camino anunciado. |
| `default-originate`, `advertise` | [Política de enrutamiento](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN). En la configuración vigente, `advertise` aparece como `advertise-map`, la forma en que lo guarda el enrutamiento. |
| `maximum-prefix`, `next-hop-self` | Aparecen en las dos listas a propósito: valen por familia, y el enrutamiento acepta los dos lugares. |

# Lo que sale marcado `<- not checked`

Estas tablas son lo que `prismash` **verifica**. El BGP del enrutamiento entiende mucho más, y lo que no está aquí se pasa sin leerse. Esto es legítimo, y por eso sale marcado con `<- not checked` en `show this` y en `show configuration`.

Note que `soft-reconfiguration inbound` está en la lista de la familia de direcciones y no en la de arriba: escrita directamente dentro de `router bgp`, sale marcada.

# Ver también

* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — la visión general
