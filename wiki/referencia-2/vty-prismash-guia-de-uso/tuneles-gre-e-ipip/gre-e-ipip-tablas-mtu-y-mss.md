# GRE e IPIP: tablas, MTU y MSS

Esta página explica las dos tablas de enrutamiento que usa un túnel y cómo ajustar el tamaño de los paquetes para que no salgan fragmentados.


:::info
**En pocas palabras:** la tabla de abajo (underlay) lleva los paquetes de fuera hasta el otro equipo; la de arriba (overlay) guarda la dirección del túnel y lo que pasa por dentro. En un GRE sobre IPv4, use `mtu 1476`; en un IPIP, `mtu 1480`.

:::

# La tabla de abajo y la de arriba

El diagrama muestra el ejemplo de la página principal: el túnel vive en la tabla principal, y la WAN en la tabla 10. El paquete que entra en el túnel recibe el encabezado GRE y se enruta en la tabla de abajo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["Este equipo"]
        subgraph cima["Tabla de arriba: overlay (principal)"]
            T["tun0<br/><small>10.255.0.1/30<br/>rutas aprendidas por dentro</small>"]
        end
        subgraph baixo["Tabla de abajo: underlay (vrf 10)"]
            W["enp1s0, la WAN<br/><small>192.0.2.1/30</small>"]
        end
    end
    R["Otro equipo<br/><small>192.0.2.2</small>"]
    T -- "el paquete recibe el encabezado GRE<br/>y se enruta en la tabla 10" --> W
    W -- "sale de 192.0.2.1<br/>hacia 192.0.2.2" --> R
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T,W prisma
```

| Tabla | Dónde se indica | Para qué |
|-------|-----------------|----------|
| la de abajo (*underlay*) | `tunnel underlay vrf <id>` en el túnel, y `vrf <id>` en la WAN | donde quedan las direcciones de los extremos y la ruta hasta el otro equipo |
| la de arriba (*overlay*) | `vrf <id>` en el túnel, o nada para la principal | donde quedan la dirección del túnel y las rutas aprendidas por dentro de él |

**Por qué separarlas:** esto impide que una ruta por defecto aprendida por el túnel se convierta en la ruta hasta el extremo del propio túnel.

El origen del túnel tiene que ser una dirección de una interfaz en la tabla de abajo. Si no lo es, el `commit check` avisa:

```
warning: interface tun0: its source is not held here
    no interface in table 0 holds 192.0.2.1; the dataplane sends from it
    anyway, and what the far end answers reaches nothing
```

# MTU y MSS

La **MTU** es el tamaño máximo de paquete que pasa sin partirse (fragmentarse). El **MSS** es el tamaño máximo de datos que TCP acuerda al principio de cada conexión.

Todo paquete que entra en el túnel recibe un encabezado:

| Tipo | Sobre IPv4 | Sobre IPv6 |
|------|------------|------------|
| GRE  | 24 bytes   | 44 bytes   |
| IPIP | 20 bytes   | 40 bytes   |

| Ajuste | Qué hace |
|--------|----------|
| sin `mtu` | el túnel queda en 1500, como cualquier interfaz; en una WAN de 1500 los paquetes llenos salen entonces fragmentados |
| `mtu 1476` en un GRE (o `mtu 1480` en un IPIP) | hace que los paquetes llenos quepan |
| `tcp-mss <n>` | baja el MSS que pide TCP en los dos sentidos; IPv6 queda 20 por debajo. Vale en cualquier interfaz, no solo en un túnel |

Medido en laboratorio: un SYN que salió con MSS 1360 llegó al otro lado con 1300, con `tcp-mss 1300`.

# Próximo paso

[GRE e IPIP: enrutamiento, CGNAT, pantallas y rechazos](/s/wiki-es/doc/gre-e-ipip-enrutamiento-cgnat-pantallas-y-rechazos-qXKOlAtrcc)
