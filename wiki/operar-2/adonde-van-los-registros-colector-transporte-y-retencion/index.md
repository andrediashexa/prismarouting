# Adónde van los registros: colector, transporte y retención

Esta página es para quien opera CGNAT y necesita responder a una orden judicial. Explica dónde quedan los registros de quién usaba cada IP pública y puerto, cómo salen del equipo y qué pasa cuando el colector se cae. Los comandos en detalle están en [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy); aquí está el porqué de cada elección.


:::info
**En pocas palabras:** el equipo **no guarda** los registros de conexión: los exporta, y su **colector** (el servidor que recibe y archiva los registros) guarda el año que exige la ley. Para la retención legal, use un transporte TCP (IPFIX o syslog). Si el colector se cae, el equipo retiene los registros en disco por un tiempo y los reenvía en orden.

:::

# El problema

El Marco Civil da Internet exige que el proveedor guarde durante un año los registros de conexión. Con CGNAT, identificar a un suscriptor a partir de *(IP pública, puerto, instante)* exige el mapeo que valía en ese instante.

* **Modo determinístico:** el mapeo es una fórmula. La configuración vigente responde, y lo que hay que guardar es el trail de configuración.
* **Modo BPA** (bloques entregados bajo demanda), y los bloques que un pool determinístico entrega desde la `reserve`: el bloque se elige en el momento en que el suscriptor lo pide. **El registro exportado es la única prueba** de quién tenía un puerto público.

Ese registro tiene que existir en algún lugar durante un año, sobrevivir a una caída del colector y poder leerse sin ayuda de quien lo escribió.

# La idea: el equipo exporta, el colector guarda

En el volumen de log del equipo quedan solo el trail de configuración y el **desborde** del exportador: los registros que un colector caído todavía no recibió.

Observe en el dibujo el camino normal (línea continua) y el desvío al disco cuando el colector desaparece (línea punteada).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["En el equipo"]
        DP(["<b>Dataplane</b><br/><small>asigna y libera bloques</small>"])
        EX(["<b>Contenedor de log</b><br/><small>en el Linux del equipo</small>"])
        SP[("Desborde en disco<br/><small>volumen de log</small>")]
    end
    C[("Colector<br/><small>guarda un año</small>")]
    DP -- "eventos de bloque" --> EX
    EX -- "IPFIX por UDP o TCP,<br/>syslog por TCP" --> C
    DP -. "sin el contenedor,<br/>el dataplane envía" .-> C
    EX -. "colector caído" .-> SP
    SP -. "vuelve primero<br/>al reconectar" .-> EX
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class DP,EX prisma
    class C ext
```

El registro es por **bloque** de puertos, no por flujo (RFC 8158): uno en la asignación, uno en la liberación, uno cuando se agotan los puertos.

|     | Volumen por día (200 mil suscriptores, modo BPA) |
|-----|--------------------------------------------------|
| Registro por bloque (este equipo) | unos 80 MB                                       |
| NAT que registrara cada flujo | cerca de 1,6 GB                                  |

Un año de retención queda en el orden de las decenas de gigabytes, y queda **en el disco del colector**, no del equipo.

# Guía

| Página | Qué responde |
|--------|--------------|
| [Registros: qué transporte elegir](/s/wiki-es/doc/registros-que-transporte-elegir-Oxah1obgLL) | IPFIX por UDP, IPFIX por TCP o syslog, y qué pide cada uno |
| [Registros: qué tiene que guardar el colector](/s/wiki-es/doc/registros-que-tiene-que-guardar-el-colector-8JT47RIQQO) | Además de las líneas: template, marcador de reinicio, número de empresa, identidad |
| [Registros: cuando el colector desaparece](/s/wiki-es/doc/registros-cuando-el-colector-desaparece-qYyHjLm84p) | Cola, desborde en disco, reenvío en orden y cuándo hay descarte |
| [Registros: dimensionar el volumen de log](/s/wiki-es/doc/registros-dimensionar-el-volumen-de-log-7qrGgwEaia) | Cuánto tiempo de colector caído aguanta el equipo |
| [Registros: verificar la exportación](/s/wiki-es/doc/registros-verificar-la-exportacion-GuYVIMkdZK) | Cómo leer `show cgnat logging` y la prueba que demuestra la retención |

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy): los comandos, el formato del registro, la identidad del suscriptor y el trail de configuración
* [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl): por qué un modo necesita exportación y el otro casi no
* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM): el tamaño del volumen de log y el espejo en dos discos
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): el disco del equipo y el volumen del log
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z): seguir el equipo desde el NMS
* [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb): el log de eventos del propio equipo (commits, enlaces, logins) es otro flujo
