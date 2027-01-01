# Entender el producto

Esta sección explica por qué el producto es como es. Léala cuando necesite decidir la arquitectura de su red o evaluar si el CGNAT por bloque de puertos se ajusta a su caso.


:::info
**En pocas palabras:** Prisma le da a cada suscriptor un **bloque de puertos** entero, en lugar de registrar cada conexión. Así el log de CGNAT baja de terabytes a un registro por bloque (modo **BPA**) o a cero (modo **determinístico**).

:::

# La idea en una frase

El **CGNAT** es la traducción que pone a muchos suscriptores con dirección privada detrás de pocas direcciones públicas. El CGNAT convencional registra cada flujo (cada conexión), y ese log se vuelve el elemento más caro del sistema.

El CGNAT por bloque le entrega a cada suscriptor un **bloque contiguo de puertos** (un rango seguido, por ejemplo de 1024 a 2047). Con eso el log baja a:

* **un registro por bloque**, en el modo **BPA** (*Bulk Port Allocation*), que asigna los bloques bajo demanda;
* **cero registros**, en el modo **determinístico**, que **calcula** el bloque con una fórmula en lugar de asignarlo.

BPA es solo el modo dinámico. El determinístico no es un tipo de BPA.

Observe en el diagrama que dos suscriptores salen por la misma dirección pública, cada uno en su rango de puertos, y que el colector recibe un registro por bloque, no por conexión.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        A["Suscriptor A<br/><small>100.64.0.10</small>"]
        B["Suscriptor B<br/><small>100.64.0.11</small>"]
    end
    P(["<b>Prisma</b><br/><small>cambia la dirección privada<br/>por una pública</small>"])
    subgraph inet["Internet"]
        S["Sitio"]
    end
    C[("Colector de logs")]
    A -- "dirección privada" --> P
    B -- "dirección privada" --> P
    P -- "203.0.113.5<br/>A: puertos 1024–2047<br/>B: puertos 2048–3071" --> S
    P -. "BPA: 1 registro por bloque<br/>determinístico: ninguno" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

# Páginas de esta sección

| Página | Responde |
|--------|----------|
| [Prisma Routing — visión general](/s/wiki-es/doc/prisma-routing-vision-general-ehYILTAs3q) | Qué es el producto, de qué está hecho y qué todavía no existe |
| [Determinístico y BPA — conceptos y mapeo](/s/wiki-es/doc/deterministico-y-bpa-conceptos-y-mapeo-LgBbN0YDcl) | Determinístico (bloque por fórmula) y BPA (bloque asignado bajo demanda): la diferencia, la cuenta y lo que exige cada uno |
| [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) | El par activo/standby con VRRP: cómo armarlo, qué preserva la conmutación y qué corta |

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la consecuencia práctica de esa elección
