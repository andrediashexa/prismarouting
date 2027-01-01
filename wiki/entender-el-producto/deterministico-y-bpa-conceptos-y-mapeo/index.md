# Determinístico y BPA — conceptos y mapeo

Esta página explica cómo se decide el bloque de puertos de un suscriptor en cada uno de los dos modos de pool, y qué cambia eso en la práctica. Léala antes de elegir el modo de un pool o de tocar cualquier campo de mapeo.


:::info
**En pocas palabras:** los dos modos le dan a cada suscriptor un **bloque contiguo de puertos**. En el **determinístico**, el bloque sale de una **fórmula** y no hay log de asignación. En el **BPA**, el bloque se **asigna bajo demanda** y cada asignación se vuelve un registro exportado.

:::

# Dos formas de CGNAT por bloque

Los dos modos cambian el registro por flujo por un **bloque contiguo de puertos** por suscriptor. Lo que cambia es **cómo** se atribuye el bloque y, con eso, qué hace falta registrar.

* **Determinístico** (`mode deterministic`): el bloque sale de una **fórmula** sobre la configuración del pool. Para saber quién usaba una IP y un puerto, basta con hacer la cuenta. No hay ningún log de asignación.
* **BPA** (`mode bpa`, *Bulk Port Allocation*): los bloques se **asignan dinámicamente**. El suscriptor recibe una primera asignación y gana más bloques en escalones, a medida que llena los que tiene. Cada asignación y cada liberación se vuelve un registro, y son esos registros los que responden quién usaba el puerto.

En BPA, tres campos controlan los escalones:

| Campo | Qué hace |
|-------|----------|
| `block-size` | El tamaño de cada escalón |
| `max-blocks` | El tope de bloques por suscriptor |
| `initial-allocation` | Una primera asignación mayor que el escalón, si usted la quiere |

Observe en el diagrama la diferencia esencial: en el determinístico la cuenta reemplaza al log; en BPA el registro exportado es el único vínculo entre el bloque y el suscriptor.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph det["Determinístico"]
        A1["Suscriptor<br/><small>100.64.0.5</small>"]
        F(["<b>Prisma</b><br/><small>calcula con la fórmula</small>"])
        B1["Dirección pública<br/>+ bloque de puertos"]
        A1 -- "llega el paquete" --> F
        F -- "siempre el mismo resultado" --> B1
    end
    subgraph bpa["BPA"]
        A2["Suscriptor<br/><small>100.64.0.6</small>"]
        L(["<b>Prisma</b><br/><small>toma de la lista de bloques libres</small>"])
        B2["Dirección pública<br/>+ bloque de puertos"]
        C[("Colector")]
        A2 -- "llega el paquete" --> L
        L -- "entrega un bloque" --> B2
        L -. "1 registro por asignación<br/>y por liberación" .-> C
    end
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,L prisma
    class C ext
```

BPA es **solo** el modo dinámico. El determinístico no es un tipo de BPA: el paraguas de los dos es el *CGNAT por bloque de puertos*, y la elección es entre determinístico y BPA.


:::info
El módulo del dataplane que hace las dos cosas se llama `bpa`, y ese nombre aparece en contadores e identificadores internos **para los dos modos**. Sigue así para no romper scripts ni equipos instalados, pero no significa que un pool determinístico sea BPA. En la VTY, los comandos son `show cgnat ...`, y `show nat64 ...` para mirar solo los pools NAT64.

:::

# Comparación lado a lado

|     | Determinístico (`mode deterministic`) | BPA (`mode bpa`) |
|-----|-------------------------------------|----------------|
| Cómo se atribuye el bloque | Por fórmula                         | Bajo demanda   |
| Log de asignación | **Ninguno**, salvo los bloques de la `reserve`, registrados uno por uno | Un registro IPFIX por bloque asignado y por bloque liberado |
| Direcciones públicas necesarias | Tienen que caber todos los suscriptores | Sobresuscripción posible |
| Prueba para la autoridad | Algoritmo + configuración vigente (trail), más los registros de los bloques de la reserva | Los registros IPFIX |
| Bloque extra para quien llena el suyo | Solo con `reserve` configurada      | Sí, hasta `max-blocks` |

**Sobresuscripción** significa tener más suscriptores de los que cabrían si todos usaran su bloque al mismo tiempo. Ejemplo: 200 mil suscriptores en determinístico con bloques de 512 puertos exigen un `/21` público. En BPA con sobresuscripción, mucho menos.


:::warning
**Un pool BPA sin exportación es un pool sobre el que nadie puede responder.** En BPA, el registro exportado es la única prueba de quién estaba detrás de un puerto público. El `commit` no rechaza ni avisa sobre un pool sin colector, porque un pool armado antes de que exista el colector es una configuración correcta. La verificación le corresponde a usted:

* `show cgnat logging` dice si la exportación está activada y hacia dónde va;
* el autotest de arranque señala una exportación que la configuración guardada activa y que el dataplane no tiene.

Lo mismo vale para un pool determinístico con `reserve`.

:::

# Para profundizar

| Página | Responde |
|--------|----------|
| [Mapeo determinístico: cómo la fórmula decide el bloque](/s/wiki-es/doc/mapeo-deterministico-como-la-formula-decide-el-bloque-GOnlcRLbpt) | La cuenta, las reglas que impone, `interleaved` frente a `blocked`, la `reserve` y por qué cambiar el pool mueve a todos |
| [Workers y handoff: por qué cada suscriptor tiene un dueño](/s/wiki-es/doc/workers-y-handoff-por-que-cada-suscriptor-tiene-un-dueno-908qfmTQBs) | Cómo se divide el tráfico entre núcleos, y por qué en BPA la sobresuscripción se mide por worker |
| [Bypass y lo que reconstruye un pool](/s/wiki-es/doc/bypass-y-lo-que-reconstruye-un-pool-RvvXzV71xQ) | Tráfico que sale sin traducción, y qué cambios tumban el pool o se aplican con tráfico |

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — donde la teoría se vuelve un campo configurable
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la consecuencia legal del modo elegido
* [Cuando se llena el bloque de un suscriptor](/s/wiki-es/doc/cuando-se-llena-el-bloque-de-un-suscriptor-LJuUIMODBQ) — `max-blocks`, `reserve` y lo que ve el operador
* [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) — por qué la fórmula no necesita sincronización, y por qué BPA no tiene esa garantía
