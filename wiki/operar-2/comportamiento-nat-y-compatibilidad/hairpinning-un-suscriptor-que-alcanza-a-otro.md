# Hairpinning: un suscriptor que alcanza a otro

Esta página explica el **hairpinning**: dos suscriptores detrás del mismo CGNAT que se alcanzan por la dirección pública. Es el síntoma que casi nadie le atribuye al CGNAT.


:::info
**En pocas palabras:** el paquete de A hacia la dirección pública de B entra en Prisma, da media vuelta (como una horquilla para el pelo, *hairpin*) y llega a B. B ve a A por la dirección **pública** de A. Prisma lo hace solo, sin configuración.

:::

# Cómo da la vuelta el paquete

Observe en el diagrama que el paquete nunca sale a internet: Prisma se da cuenta de que el destino es una dirección suya y lo entrega a B.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as Suscriptor A (100.64.0.5)
    participant N as Prisma
    participant B as Suscriptor B (100.64.0.6)
    A->>N: Hacia la dirección pública de B (203.0.113.18:1536)
    Note over N: Cambia el origen de A por su pública (203.0.113.17:1536)
    Note over N: El destino es mío: busco el mapeo de B
    N->>B: De 203.0.113.17:1536 hacia 100.64.0.6:5060
    Note over B: A aparece como externo, como exige la REQ-9
```

B ve a A por la dirección **pública** de A, como exige la RFC. Mostrar la dirección privada filtraría la topología interna y rompería la respuesta, porque B respondería a una dirección que no sabe enrutar.

# El síntoma cuando falta hairpinning

Sin hairpinning, el paquete sale traducido correctamente y se enruta hacia una dirección que el propio equipo posee, sin nada que lo envíe de vuelta. El síntoma es específico y difícil de atribuir:

* una cámara que responde desde la calle, pero no desde el vecino;
* un servicio alojado en casa que funciona para todo el mundo **menos** para quien es del mismo proveedor;
* un juego que aloja partidas para todos, menos para los jugadores del mismo proveedor.

# Paquete sin sesión

Un paquete dirigido a una de nuestras direcciones públicas **sin sesión en ese puerto** se descarta, no se reenvía. Se cuenta aparte de un hairpin exitoso, para que los dos casos se puedan distinguir.

# Cómo verificar

```
show cgnat drops
```

El descarte de paquetes sin sesión en el puerto aparece separado del hairpin que salió bien. Si el destino es el suscriptor B, revise también `show cgnat subscriber 100.64.0.6` para ver si tiene una sesión abierta en ese puerto.

# Ver también

* [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) — la visión general
* [Filtrado: quién puede responder](/s/wiki-es/doc/filtrado-quien-puede-responder-yh3t0hLRDc)
