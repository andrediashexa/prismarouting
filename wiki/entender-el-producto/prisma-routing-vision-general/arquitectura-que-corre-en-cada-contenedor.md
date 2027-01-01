# Arquitectura: qué corre en cada contenedor

Esta página muestra cómo se dividen las partes del equipo. Sirve para entender dónde actúa cada comando y qué sigue en pie cuando una parte falla.


:::info
**En pocas palabras:** sobre un sistema base Debian 12 con kernel propio, el dataplane, el enrutamiento y la gestión corren cada uno en su **contenedor** (un entorno aislado, con sus propios límites). El operador siempre entra por la VTY única, el `prismash`.

:::

# El diagrama

Observe que el tráfico de los suscriptores solo pasa por el dataplane. La gestión configura las otras partes, pero no está en el camino de los paquetes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    SUB["Suscriptores<br/><small>100.64.0.0/10</small>"]
    OP["Operador<br/><small>consola o SSH</small>"]
    subgraph BOX["Appliance Prisma Routing"]
        VTY["Gestión<br/><small>prismash, la VTY única</small>"]
        HOST["Sistema base<br/><small>cuentas, SSH, SNMP, reboot</small>"]
        VPP(["<b>Dataplane</b><br/><small>VPP/DPDK + CGNAT</small>"])
        FRR["Enrutamiento<br/><small>FRR: BGP, OSPF, IS-IS, BFD</small>"]
    end
    NET["Internet"]
    COL[("Colector")]
    SUB -- "tráfico por la LAN" --> VPP
    VPP -- "tráfico traducido por la WAN" --> NET
    OP -- "inicia sesión" --> VTY
    VTY -. "configura" .-> VPP
    VTY -. "configura" .-> FRR
    VTY -. "pide cambios del sistema" .-> HOST
    FRR -- "instala rutas (linux_cp)" --> VPP
    VPP -. "registros IPFIX (RFC 8158)" .-> COL
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class VPP prisma
    class COL ext
```

# El papel de cada parte

* **El dataplane** hace el reenvío y la traducción. Las placas que usa salen de Linux y pasan a ser suyas.
* **El enrutamiento** es FRR. Ve cada interfaz del dataplane a través de un par en Linux (`linux_cp`) e instala las rutas en la tabla de reenvío del dataplane.
* **La gestión** es donde corre el `prismash`: la VTY única, que configura CGNAT, interfaces, enrutamiento y el sistema desde la misma interfaz. Cada inicio de sesión entra en ella con su propia cuenta y su propio rol.
* **El sistema base** se encarga de lo que el contenedor de gestión no puede hacer solo: cuentas, SSH, SNMP, resolvedores, reinicio y apagado. La VTY le **pide** esos cambios a un servicio del host, que solo acepta una lista cerrada de comandos.
* El `start shell`, restringido a administradores, abre un shell **en el sistema base**, no en el contenedor.

## Dos contenedores auxiliares

* **Registros para el colector.** Los registros de bloque que van al colector por TCP, y normalmente también el IPFIX por UDP, salen de un contenedor propio, con memoria limitada. Así un colector lento, o la reposición de un archivo de desborde, no le cuesta paquetes al dataplane. Si ese contenedor no está en servicio, el dataplane vuelve a enviarlos él mismo en cerca de un segundo.
* **PPPoE.** Cuando está configurado, corre en un quinto contenedor, con límites de memoria propios. Una falla suya no se lleva el reenvío, el enrutamiento ni la VTY. Un equipo sin PPPoE no lo inicia.

# Cómo habla la VTY con el dataplane

Todo cambio en el dataplane va por su **API binaria**, a través de una conexión abierta al inicio de cada sesión de la VTY y mantenida mientras esta dura. No va por la línea de comandos de texto del dataplane, que sale con código cero incluso cuando falla.


:::info
Si el contenedor de gestión no está en pie, el inicio de sesión cae en la VTY del propio sistema base, como antes. Un equipo con ese contenedor detenido sigue accesible.

:::

# Ver también

* [Prisma Routing — visión general](/s/wiki-es/doc/prisma-routing-vision-general-ehYILTAs3q)
* [Estado de cada componente y lo que no existe](/s/wiki-es/doc/estado-de-cada-componente-y-lo-que-no-existe-dzL8jzkYYe)
