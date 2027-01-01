# Workers y handoff: por qué cada suscriptor tiene un dueño

Esta página explica cómo el equipo reparte el trabajo entre los núcleos de CPU sin que se disputen la misma memoria, y el efecto de eso en el dimensionamiento de un pool BPA.


:::info
**En pocas palabras:** cada suscriptor tiene un **worker dueño**, calculado a partir del propio paquete. Sus paquetes, en las dos direcciones, se llevan a ese worker antes de traducir. En BPA, eso hace que la sobresuscripción se mida **por worker**: dimensione según el piso que muestra `show cgnat pool`.

:::

# El problema

Un **worker** es un núcleo de CPU dedicado a procesar paquetes. El estado de sesión y el mapa de puertos de cada suscriptor quedan **en un solo worker, sin lock** (sin traba de acceso compartido, lo que hace todo más rápido).

Eso solo es seguro si **las dos direcciones de un suscriptor llegan al mismo worker**. El **RSS** de la placa (la función que reparte los paquetes entre los núcleos) no da esa garantía: a la salida hace hash sobre la dirección privada, a la entrada sobre la pública.

# La solución: el handoff

El equipo reenvía el paquete al worker dueño del suscriptor **antes** de traducir. Eso es el **handoff** (el paso del paquete de un worker a otro), y está verificado sobre paquetes reales, no sobre contadores.

El dueño se calcula **a partir del propio paquete, por aritmética**. En la vuelta, sale de la dirección pública y del puerto. Eso es lo que evita una tabla compartida entre workers.

Observe en el diagrama que la ida y la vuelta llegan a workers diferentes, pero las dos terminan en el mismo dueño.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    A["Suscriptor<br/><small>100.64.0.5</small>"]
    S["Sitio en Internet"]
    subgraph caixa["Prisma"]
        W1["Worker 1<br/><small>recibió la ida</small>"]
        W2["Worker 2<br/><small>recibió la vuelta</small>"]
        W3(["<b>Worker 3</b><br/><small>dueño del suscriptor:<br/>traduce</small>"])
    end
    A -- "ida: hash sobre la dirección privada" --> W1
    S -- "vuelta: hash sobre la dirección pública" --> W2
    W1 -- "handoff: dueño según la dirección privada" --> W3
    W2 -- "handoff: dueño según la pública y el puerto" --> W3
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W3 prisma
```

## Separar quién recibe de quién traduce

Con `cgnat-workers <n>`, en `system` > `cpu`, solo los últimos `n` workers son dueños de suscriptores y traducen. Los demás solo reciben paquetes de la placa y se los entregan al dueño. Sin ese ajuste, todo worker hace las dos cosas. La página [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) dice cómo elegir.

# En BPA, el pool se reparte por worker

Asignar bloques sería estado compartido entre workers. Para evitarlo, los bloques de un pool dinámico se **dividen entre los workers**, y cada worker solo le entrega a un suscriptor bloques de su propia porción.

El worker de un suscriptor queda fijado por su dirección, no por un contador. Así que nada equilibra las porciones.


:::warning
**En BPA, la sobresuscripción se mide por worker, no en el pool entero.** Una porción puede agotarse mientras otra todavía tiene bloques libres, y un suscriptor puede ser rechazado con bloques sobrando al lado.

:::

Por eso `show cgnat pool` muestra, debajo de la capacidad, el número que el pool **garantiza** para cualquier conjunto de suscriptores, cuando ese número es menor que la capacidad. **Es contra ese piso que se dimensiona un pool BPA.**

| Situación | Pérdida respecto a la capacidad |
|-----------|---------------------------------|
| Direcciones internas entregadas en secuencia desde el inicio del rango (un pool DHCP que se llena de abajo hacia arriba) | Nula                            |
| Pools pequeños con muchos workers | Grande                          |

En el determinístico no hay porción que perder: el bloque es la cuenta, y el piso es igual a la capacidad.

## Préstamo entre workers (`rebalance`)

Existe un mecanismo que presta un bloque libre de un worker a otro. Corre en el ciclo de un segundo en el que el equipo ya expira los bloques ociosos. Funciona, pero **viene desactivado**. `rebalance enable`, en `nat` > `cgnat`, lo activa.

* Medido con suscriptores que reintentan por su cuenta, casi elimina los rechazos de la porción que se agotó, a costa de algunos rechazos iniciales en los workers que prestan.
* Con carga uniforme no ayuda y puede empeorar un poco. Por eso viene desactivado.

Dimensione según el piso.

# Próximo paso

* [Bypass y lo que reconstruye un pool](/s/wiki-es/doc/bypass-y-lo-que-reconstruye-un-pool-RvvXzV71xQ)
