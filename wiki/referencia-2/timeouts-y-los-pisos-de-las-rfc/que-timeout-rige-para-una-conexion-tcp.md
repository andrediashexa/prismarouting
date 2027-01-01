# Qué timeout rige para una conexión TCP

Esta página explica cómo una sesión TCP cambia de timeout a lo largo de su vida. Es lo que decide cuánto tiempo queda un puerto fuera de circulación después de que terminó la conexión.


:::info
**En pocas palabras:** una conexión cerrada con **reset** devuelve el puerto casi al instante; una cerrada con el cierre normal espera el transitorio (240 s), no las dos horas. Solo queda en `tcp-established` la conexión que **nadie cerró**.

:::

# Los estados

Los cuatro pisos no se aplican todos al mismo tiempo. Una sesión TCP cambia de timeout según lo que pasa por ella.

Observe en el diagrama que solo el camino "nadie cerró" retiene el puerto durante el tiempo largo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    S["SYN enviado<br/><small>tcp-syn, 20 s</small>"]
    E["Establecida<br/><small>tcp-established</small>"]
    T["Cerrándose<br/><small>tcp-transitory</small>"]
    L(["<b>Puerto liberado</b>"])
    S -- "handshake completo" --> E
    S -- "nunca se estableció: expira" --> L
    E -- "FIN de cualquier lado" --> T
    T -- "expira" --> L
    E -- "RST de cualquier lado" --> L
    E -. "nadie cerró: espera<br/>el tcp-established entero" .-> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class L prisma
```

| Estado de la conexión | Timeout que rige | Por qué |
|-----------------------|------------------|---------|
| SYN enviado, nunca se estableció | `tcp-syn` (20 s por defecto) | Un host que barre internet produce uno de estos por sondeo; retenidos por el transitorio, agotarían el bloque del propio suscriptor |
| Establecida           | `tcp-established` | La conexión está viva, aunque ociosa |
| FIN visto, de cualquiera de los lados | `tcp-transitory` | Alguien empezó a cerrar: sale del timeout largo al instante |
| RST visto, de cualquiera de los lados | Ninguno: el puerto se libera | Un reset terminó la conexión; no hay nada que retener |

El seguimiento vale **en los dos sentidos**: el reset o el cierre cuentan vengan de donde vengan, porque quien cierra una conexión puede ser tanto el suscriptor como el otro lado.

# Lo que esto dice sobre un bloque lleno


:::info
Esto importa cuando un suscriptor llena el bloque sin tráfico que lo justifique. Si los puertos estuvieran retenidos por conexiones ya cerradas, el número bajaría solo en pocos minutos. Un bloque que no se vacía es un bloque lleno de sesiones que nadie cerró (una aplicación que abandona sockets, o un host infectado), y no de restos de lo que ya terminó.

:::

# Próximo paso

* [Configurar los timeouts y la retención de bloque](/s/wiki-es/doc/configurar-los-timeouts-y-la-retencion-de-bloque-6zngag8AWb)
