# Logging IPFIX y trail de auditoría

Esta página explica cómo el equipo permite responder *"¿quién estaba usando esta IP pública, en este puerto, en este instante?"*. Son dos herramientas diferentes, una para cada modo de pool.


:::info
**En pocas palabras:** en un pool **determinístico**, responden la fórmula más la configuración vigente, y el **trail de configuración** prueba qué configuración valía. En un pool **BPA**, responden los registros de conexión (**IPFIX** o syslog) que el equipo exporta a **su colector**. El equipo no guarda el año de registros: quien lo guarda es el colector.

:::

# Quién responde, en cada modo

| Modo del pool | Quién responde la pregunta | Por qué |
|---------------|----------------------------|---------|
| `deterministic` | la aritmética, más `show cgnat history` probando qué configuración estaba vigente | no existen eventos de asignación por suscriptor: la fórmula es siempre la misma |
| `bpa`         | los registros IPFIX o syslog guardados en el colector | el bloque se entrega cuando aparece el suscriptor, así que solo el registro dice de quién era |

**IPFIX** es un formato estándar para exportar registros de red a un **colector**, el servidor que recibe y guarda esos registros.

El diagrama muestra lo que queda en cada lugar. Observe que el historial de un año queda en el colector, y el equipo guarda solo el trail y lo que todavía no logró entregar.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph caixa["En el equipo (volumen de log)"]
        P(["<b>Prisma</b>"])
        T["Trail de configuración<br/><small>qué definición valía, y quién la cambió</small>"]
        S["Spill (desborde)<br/><small>lo que el colector todavía no recibió</small>"]
    end
    C[("Su colector<br/><small>guarda el año de registros</small>")]
    P -- "anota cada cambio" --> T
    P -- "pool BPA: un registro por bloque<br/>(IPFIX o syslog)" --> C
    P -. "colector caído" .-> S
    S -. "lo entrega cuando vuelve" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```


:::info
**El equipo no guarda los registros de conexión: los exporta, y quien guarda el año de retención es su colector.** El volumen de log del equipo tiene solo dos cosas: el trail de configuración y el **spill** (desborde) del exportador (los registros que un colector caído todavía no recibió). El spill de cada transporte se detiene en un techo tomado del tamaño de ese volumen: en los 30 GB predeterminados, cerca de 267 días de IPFIX sobre TCP a 200 mil suscriptores. Cuando el spill no está en un volumen propio, el techo es 256 MB. Ese techo es lo que dice cuánto tiempo aguanta el equipo exportando hacia un colector inalcanzable, y nada ahí es historial.

:::

# Modo determinístico: la configuración es el log

No existen eventos de asignación por suscriptor, así que no hay nada que exportar. La prueba que se ofrece a una autoridad es:

> el algoritmo, más la configuración que estaba vigente en ese instante

Eso solo se sostiene mientras se sepa **qué** configuración estaba vigente. Para eso existe el [trail de configuración](/s/wiki-es/doc/el-trail-de-configuracion-quien-cambio-que-FfDOjtPnaV).


:::warning
**Una excepción: la** `**reserve**`**.** Un pool determinístico con `reserve` guarda bloques fuera de la fórmula para entregarlos a quien llena su propio bloque. Esos son justamente los bloques que la fórmula **no** produce. Cada uno sale como `natEvent 16` al entregarse y `natEvent 17` al volver, igual que un bloque de un pool BPA. Un pool así necesita la exportación activada, como un pool BPA.

:::

# Las páginas de este tema

| Página | Qué trae |
|--------|----------|
| [El trail de configuración: quién cambió qué](/s/wiki-es/doc/el-trail-de-configuracion-quien-cambio-que-FfDOjtPnaV) | lo que guarda el trail, cómo nombra al operador y `show cgnat history` |
| [Modo BPA: IPFIX por bloque, el nombre del suscriptor y el syslog](/s/wiki-es/doc/modo-bpa-ipfix-por-bloque-el-nombre-del-suscriptor-y-el-syslog-zz3Rgj9j6c) | el IPFIX por bloque, el suscriptor en el registro y el syslog |
| [El formato del registro, las fallas y la verificación del trail](/s/wiki-es/doc/el-formato-del-registro-las-fallas-y-la-verificacion-del-trail-aNbZJRjheA) | el formato RFC 8158, las fallas y la verificación |

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — cómo leer `show cgnat translation` y lo que prueba
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — el procedimiento para atender una orden judicial
* [Reenvío de puertos (port forward)](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) — el bloque fijado por un forward, y por qué es una asignación
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — lo que guarda el volumen de log, y lo que borra una reinstalación
* [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb) — el log de eventos del propio equipo (commits, enlaces, logins) es otro flujo
