# VTY prismash — guía de uso

El `prismash` es la línea de comandos (VTY) de Prisma Routing. Esta página muestra cómo está organizada y lo lleva a las páginas de cada grupo de comandos.


:::info
**En pocas palabras:** la misma VTY configura el CGNAT **y** el enrutamiento. Usted edita una copia de trabajo (la **candidata**), la revisa y solo entonces la aplica con `commit`. Para que la configuración sobreviva a un reinicio, grábela con `save`.

:::

# Cómo está organizada la VTY

El modelo es el de la configuración candidata, al estilo Juniper. La **candidata** es un borrador: todo lo que usted escribe en el modo de configuración va a ella, y no al equipo.

El diagrama muestra los dos modos y los bloques principales. Observe que cada bloque es un nivel dentro del modo de configuración: usted entra escribiendo su nombre y sube con `exit`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    O(["<b>Modo operacional</b><br/><small>prisma&gt;</small>"])
    G(["<b>Modo de configuración</b><br/><small>[edit]</small>"])
    subgraph blocos["Bloques (exit sube)"]
        N["NAT<br/><small>nat, después cgnat o nat64,<br/>después pool NOMBRE</small>"]
        I["Interfaz<br/><small>interface NOMBRE</small>"]
        R["Enrutamiento<br/><small>router static, router bgp, ospf...</small>"]
        S["Sistema<br/><small>system, después dataplane,<br/>cpu, memory, hardware...</small>"]
        X["Otros bloques<br/><small>policy-options, user, snmp-user,<br/>pppoe, aaa</small>"]
    end
    O -- "configure entra;<br/>exit en la raíz vuelve" --> G
    G -- "nat" --> N
    G -- "interface" --> I
    G -- "router" --> R
    G -- "system" --> S
    G -- "y otros" --> X
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class O,G prisma
```

La tabla completa de modos y prompts, y cómo moverse entre ellos, está en [Modos y prompts de la VTY](/s/wiki-es/doc/modos-y-prompts-de-la-vty-ImxH7Chsr4).

# El ciclo de trabajo

Todo cambio sigue este camino:

```
configure                    entra en configuración
  ... ediciones ...          cambian la candidata, no la máquina
show configuration compare   lo que cambiaría
commit check                 valida sin aplicar
commit                       aplica
exit                         vuelve al operacional
save                         graba en disco para sobrevivir al arranque
```

**Nada de lo que usted edita llega al equipo antes del** `**commit**`**.** Editar es seguro; aplicar es el paso consciente.


:::warning
`**commit**` **no graba en disco: eso lo hace** `**save**`**.** Una configuración aplicada con `commit` y no guardada desaparece en el próximo arranque. Son dos pasos porque son dos decisiones: "que rija ahora" y "que siga rigiendo después de reiniciar".

:::

# Páginas de esta guía

| Página | Qué responde |
|--------|--------------|
| [Modos y prompts de la VTY](/s/wiki-es/doc/modos-y-prompts-de-la-vty-ImxH7Chsr4) | En qué modo estoy y qué dice el prompt |
| [Moverse en la VTY: show this, top, up y Ctrl-C](/s/wiki-es/doc/moverse-en-la-vty-show-this-top-up-y-ctrl-c-qzu6IcolKv) | Ver el nivel actual, subir y bajar en la jerarquía, `commit` en cualquier nivel y Ctrl-C |
| [Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos](/s/wiki-es/doc/descubrir-comandos-en-el-vty-el-las-abreviaturas-y-los-rechazos-5Ua7HWOTAy) | Cómo ayudan el `?` y el TAB, qué abreviaturas valen y qué rechaza el equipo en el momento |
| [Comandos del VTY: operativo, configuración y cambios masivos](/s/wiki-es/doc/comandos-del-vty-operativo-configuracion-y-cambios-masivos-Sm7TjEZzzS) | Los comandos de cada modo, `replace pattern` y `rename` |
| [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun) | Unir la casa matriz y las sucursales por túneles con eBGP y BFD |
| [SD-WAN: selección de camino por calidad del enlace](/s/wiki-es/doc/sd-wan-seleccion-de-camino-por-calidad-del-enlace-W20FPSFXv3) | Medir pérdida, latencia y jitter y sacar el tráfico de un camino malo |
| [SD-WAN: desvío de tráfico por prefijo y DSCP](/s/wiki-es/doc/sd-wan-desvio-de-trafico-por-prefijo-y-dscp-IIaxExzg6U) | Enviar un tráfico elegido por un túnel elegido |
| [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat) | La interfaz de túnel, las tablas, MTU y MSS |
| [Túneles WireGuard](/s/wiki-es/doc/tuneles-wireguard-0QIN26leO0) | El túnel cifrado con claves WireGuard |
| [Túneles IPsec](/s/wiki-es/doc/tuneles-ipsec-UOStHl8Pfc) | El túnel IKEv2 para otros fabricantes |

# Bloques con página propia

Los bloques con muchas declaraciones están documentados aparte, cada uno con la tabla completa de lo que acepta:

| Bloque | Página |
|--------|--------|
| `interface <nombre>`: direcciones, VLAN, VRF, MTU, MAC, lado del CGNAT, VRRP, OSPF e IS-IS en la interfaz, loopbacks, bundles | [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) |
| `pool <nombre>`, dentro de `nat` > `cgnat` | [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) |
| el nivel `cgnat`: logging, timeouts globales, memoria | [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) |
| `router bgp`, `rpki` | [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) |
| `policy-options`: listas, `policy-statement` y términos, aplicados en BGP, en OSPF e IS-IS y en lo que va a la tabla de reenvío | [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) |
| `router static`, OSPF, IS-IS, route-maps, `ssh`, `user`, `snmp`, `dns` | [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) |
| `pppoe`: interfaces de acceso, direcciones, límites, sesiones | [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) |
| `aaa` > `radius`: servidores RADIUS, failover, Disconnect y CoA | [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) |

# Ver también

* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ): la VTY aplicada de principio a fin
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg): direcciones, VLAN, VRF y el resto del bloque de interfaz
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): campo por campo, y cuáles tiran sesiones
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx): vecinos, peer groups, familias de direcciones, política y RPKI
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3): rutas estáticas, IGPs, cuentas y el agente SNMP
* [Commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3): aplicar, deshacer y grabar
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX): todo lo que muestra el equipo
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY): tareas listas, sin armarlas desde cero
