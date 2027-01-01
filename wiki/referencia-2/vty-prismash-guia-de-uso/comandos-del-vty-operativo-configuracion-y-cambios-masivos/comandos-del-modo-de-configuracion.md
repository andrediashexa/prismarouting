# Comandos del modo de configuración

Esta página lista lo que usted puede escribir en el modo de configuración (`prisma# [edit]`). Úsela como mapa: cada línea dice qué hace el comando y, cuando el bloque es grande, qué página lo detalla.


:::info
**En pocas palabras:** cada bloque (`nat`, `interface`, `router ...`, `system`...) es un nivel en el que usted entra. Los comandos de trabajo (`commit`, `rollback`, `show`, `ping`, `top`, `up`, `replace`) valen en cualquier nivel.

:::

# Ejemplo comentado

```
configure
 interface tun0
  tunnel mode wireguard
  ...
  exit
 commit
```

Usted entra en configuración, abre el bloque de una interfaz de túnel, escribe las líneas, sale del bloque con `exit` y aplica con `commit`.

# NAT, interfaces y túneles

| Comando | Qué hace |
|---------|----------|
| `nat`   | entra en la jerarquía de NAT; dentro de ella, `cgnat` contiene pools, logging, timeouts y la memoria del CGNAT, y `nat64` contiene los pools NAT64 |
| `interface <nombre>` | entra en la configuración de una interfaz, o crea una subinterfaz, un loopback o un bundle LACP |

| Bloque | Página |
|--------|--------|
| `interface tun<n>`: túneles GRE e IPIP: modo, extremos, tabla de abajo | [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) |
| `interface tun<n>` con `tunnel mode wireguard`: túnel cifrado: claves, peer, keepalive | [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0) |
| `interface tun<n>` con `tunnel mode ipsec`: túnel IKEv2 para otros fabricantes: claves, certificados, propuestas | [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc) |

# SD-WAN

| Bloque | Página |
|--------|--------|
| `router bgp` con `bgp listen range`: hub y sucursales del SD-WAN, BFD, dos hubs y la política contra fugas | [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) |
| `quality` en `interface tun<n>`: mide pérdida, latencia y jitter y degrada el camino malo en BGP | [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) |
| `traffic-steering`: envía por un túnel elegido el tráfico de un prefijo o de una marca DSCP, y vuelve a la tabla de enrutamiento cuando el túnel no puede llevarlo | [SD-WAN: desvío de tráfico por prefijo y DSCP](/s/wiki-es/doc/sd-wan-desvio-de-trafico-por-prefijo-y-dscp-IIaxExzg6U) |

# Enrutamiento y política

| Comando | Qué hace |
|---------|----------|
| `router static` | entra en el bloque de rutas estáticas |
| `router bgp <AS>` / `router ospf [vrf <nombre>]` / `router ospf6` / `router isis <nombre>` | protocolos de enrutamiento (FRR) |
| `rpki`  | validación de origen: las cachés que consulta este equipo |
| `bfd`   | detección de fallas en fracciones de segundo: sesiones y perfiles; quien lo usa dice `bfd` en su propia declaración (un vecino BGP, una ruta estática) |
| `fib-policy bgp\|ospf\|isis\|static <política>` | qué rutas de un protocolo van a la tabla de reenvío, por una `policy-statement` |
| `policy-options` | política de enrutamiento en el formato de Junos: listas de prefijos, comunidades, AS-path y `policy-statement` |
| `ip prefix-list <nombre> ...` / `ipv6 prefix-list <nombre> ...` | una lista de prefijos, en la sintaxis de FRR, para hacer match en route-map |
| `bgp as-path access-list` / `bgp community-list` / `bgp large-community-list` | las listas que consulta una route-map |

# Sistema, suscriptores y acceso al equipo

| Comando | Qué hace |
|---------|----------|
| `system` | la máquina: `dataplane` (la placa entregada al dataplane), `cpu` (núcleos por rol), `memory` (memoria por rol), `hardware` (ajustes de los drivers de las placas), `logging` (adónde va el registro de eventos) y `management` (la VRF de gestión) |
| `pppoe` | suscriptores PPPoE: interfaces de acceso, direcciones, límites |
| `aaa`   | autenticación y contabilización: los servidores RADIUS, en `radius` |
| `hostname <nombre>` / `no hostname` | el nombre del equipo: el de Linux, el de FRR y el `sysName` de SNMP, y lo que muestra el prompt |
| `dns server <dirección>` / `no dns server <dirección>` | los resolvedores que consulta el equipo, hasta tres |
| `ssh ...` | daemon SSH |
| `user <nombre>` | una cuenta que puede iniciar sesión |
| `snmp ...` | agente SNMP, de solo lectura por construcción |
| `snmp-user <nombre>` | un usuario SNMPv3 |
| `api ...` | la API de gestión (gRPC, TLS mutuo), desactivada por defecto |

# Comandos de trabajo, en cualquier nivel

| Comando | Qué hace |
|---------|----------|
| `commit ...` | aplica la candidata; vale en cualquier nivel |
| `rollback <0-19>` | carga en la candidata una revisión que ya pasó por commit |
| `show ...` | muestra información |
| `ping` / `traceroute` / `mtr <host>` | las mismas sondas del modo operacional, en cualquier nivel |
| `top` / `up [<n>]` | se mueve en la jerarquía sin salir del modo de configuración |
| `replace pattern <regex> with <sustituto> [upto <n>] [\| compare]` | reemplaza una expresión regular en toda la candidata, o solo en el nivel en el que usted está (vea [replace pattern](/s/wiki-es/doc/replace-pattern-cambiar-un-texto-en-muchas-lineas-9fTnMQTU0u)) |
| `rename <ruta> <nombre> to <nombre-nuevo>` | renombra un pool, una prefix-list, una route-map, un peer-group o una interfaz creada por la configuración, y todo lo que apunta a él (vea [rename](/s/wiki-es/doc/rename-renombrar-y-seguir-las-referencias-OWzcXPzbgg)) |
| `exit`  | sale del nivel actual; en la raíz, sale del modo de configuración |

# Próximo paso

[Declaraciones que cambiaron de lugar](/s/wiki-es/doc/declaraciones-que-cambiaron-de-lugar-r0nVzhz2BK), si usted viene de una versión antigua.
