# Enviar el log de eventos del equipo al syslog del NOC

Esta página es para quien quiere ver en el syslog del NOC lo que pasa en el equipo, sin tener que entrar en él: commits, reinicios y su causa, enlaces, módulos, sesiones BGP y BFD, pools sin bloques, logins.


:::info
**En pocas palabras:** el equipo guarda un **registro de eventos** (unos 3000 eventos). Usted lo lee con `show log` y lo envía a hasta cuatro colectores syslog con `system` > `logging`. Prefiera TCP: no se pierde nada mientras el colector está caído.

:::


:::warning
**Esto no es la exportación de los registros del CGNAT.** Quién usó qué IP pública y puerto, para responder a una orden judicial, sale por `nat` > `cgnat` > `logging` (IPFIX o syslog). Eso está en [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) y [Adónde van los registros: colector, transporte y retención](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V). El log de eventos de esta página **no lleva** ningún registro de conexión: configurar solo `system` > `logging` deja al equipo sin la retención que exige la ley.

:::

# Dos registros, dos configuraciones

El equipo tiene dos flujos de log que no se mezclan. Una configuración nunca toca la otra, y ninguno lleva las líneas del otro. Envíe cada uno a un colector distinto: el del NOC y el de la retención legal.

Observe en el diagrama que cada flujo tiene su propia configuración y su propio destino.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["En el equipo"]
        R(["<b>Registro de eventos</b><br/><small>commits, reinicios, enlaces,<br/>BGP, BFD, pools, logins</small>"])
        D(["<b>Dataplane</b><br/><small>bloques del CGNAT</small>"])
    end
    O["Operador en la VTY"]
    N[("Syslog del NOC")]
    C[("Colector de la<br/>retención legal")]
    R -- "show log<br/>monitor log" --> O
    R -- "system &gt; logging" --> N
    D -- "nat &gt; cgnat &gt; logging" --> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class R,D prisma
    class N,C ext
```

|     | Log de eventos (esta página) | Registros del CGNAT |
|-----|------------------------------|---------------------|
| Qué dice | qué le pasó al equipo        | quién tenía qué IP pública y puerto |
| Para qué sirve | operación, NOC, auditoría interna | responder a una orden judicial, retención de un año |
| Dónde se configura | `system` > `logging`         | `nat` > `cgnat` > `logging` |
| En el propio equipo | `show log`, `monitor log`, `show system logging` | `show cgnat logging`, `monitor cgnat logging` |
| En el syslog | APP-NAME `prisma-routing`, facility `daemon` (3) | APP-NAME `prisma-cgnat`, facility `local0` (16) si no se indica nada |

El APP-NAME y la facility distintos permiten que un colector que recibe los dos los separe con un filtro.

# Guía de páginas

| Página | Qué responde |
|--------|--------------|
| [Log de eventos: qué entra en el registro](/s/wiki-es/doc/log-de-eventos-que-entra-en-el-registro-DMlkDctXWG) | Quién escribe, cuánto cabe, los niveles, los orígenes y los tipos de evento |
| [Log de eventos: leerlo en el propio equipo](/s/wiki-es/doc/log-de-eventos-leerlo-en-el-propio-equipo-9PD0bEck67) | `show log` y `monitor log`, con los filtros |
| [Log de eventos: enviarlo al syslog del NOC](/s/wiki-es/doc/log-de-eventos-enviarlo-al-syslog-del-noc-ag6RdRO8ja) | Configurar los destinos, elegir UDP o TCP, salir por la VRF de gestión y verificar la entrega |
| [Log de eventos: qué llega al colector](/s/wiki-es/doc/log-de-eventos-que-llega-al-colector-145DBnqPDX) | El formato del mensaje, los campos y las otras salidas (API y SNMP) |

# Ver también

* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z)
