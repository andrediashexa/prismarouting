# show cgnat translation: de quién era la IP y el puerto

Esta página muestra cómo descubrir qué suscriptor estaba detrás de una IP pública y un puerto, ahora o en un instante pasado. Es el comando que responde una orden judicial, y su respuesta dice cuánto vale como prueba.


:::info
**En pocas palabras:** `show cgnat translation <ip> <puerto>` da el suscriptor. `FORMULA` en la respuesta quiere decir pool determinístico, y vale para el pasado. `BPA` o `DETERMINISTIC RESERVE` con `NOW ONLY` describe solo el ahora: el pasado está en el log de bloques que se envió al colector.

:::

# Ejemplo

```
show cgnat translation <endereço-público> <porta> [at <tempo>]
```

* Sin `at`, la respuesta es para ahora.
* Con `at`, la respuesta es para un instante pasado, escrito como el `since` de `show log`: `2026-10-05T14:00`, o `2h` hacia atrás desde ahora.
* En un equipo con PPPoE, la respuesta trae abajo la sesión PPPoE que tenía esa dirección interna, ahora o en el instante pedido.

# Cómo leer la respuesta

En el diagrama, observe que la palabra de la respuesta decide dónde está la prueba del pasado.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart TD
    T(["<b>show cgnat translation</b><br/><small>IP pública + puerto</small>"])
    Q{"¿Qué trae la respuesta?"}
    A["<b>FORMULA</b> · past or present<br/><small>pool determinístico: la cuenta es estable<br/>y vale para un instante pasado</small>"]
    B["<b>BPA</b> o <b>DETERMINISTIC RESERVE</b> · NOW ONLY<br/><small>asignación bajo demanda:<br/>describe solo el ahora</small>"]
    H["show cgnat history<br/><small>qué configuración valía en la fecha</small>"]
    C[("Colector IPFIX<br/><small>registros de bloque</small>")]
    T --> Q
    Q -- "pool determinístico" --> A
    Q -- "bloque BPA o de la reserva" --> B
    A -- "confirme con" --> H
    B -- "el pasado está en" --> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class T prisma
    class C ext
```

| La respuesta trae | Qué quiere decir |
|-------------------|------------------|
| `FORMULA`, `past or present` | Pool **determinístico**: el suscriptor se calcula con una cuenta fija sobre la configuración. La cuenta es estable, así que vale para un instante pasado, junto con `show cgnat history` |
| `BPA` o `DETERMINISTIC RESERVE`, `NOW ONLY` | Bloque **BPA** (asignado bajo demanda) o de la reserva. Describe el **ahora**. El pasado está en los registros IPFIX que se enviaron al colector |

Una respuesta de bloque BPA o de la reserva **nunca** afirma `FORMULA`. Esa negativa es deliberada: tratar una asignación bajo demanda como si fuera aritmética estable sería presentar como prueba algo que no sostiene la afirmación.

## Cuándo se rechaza el `at`

El `at` solo vale donde la respuesta es la fórmula: un pool determinístico, fuera de la reserva. La fórmula vale para cualquier instante.

Para un bloque BPA o de la reserva, el equipo rechaza el `at` e indica dónde está el pasado:

* el log de bloques da la dirección interna;
* `show pppoe history address <a> at <tempo>` da la sesión.

# El registro de configuración: `show cgnat history`

En el modo determinístico, `show cgnat history` es el otro lado de la respuesta: qué configuración estaba vigente en esa fecha, y quién la puso ahí.

`show cgnat history verify` prueba que ese registro no se alteró después. Verifica el encadenamiento de hashes y nombra la primera entrada que no coincide.


:::warning
Ejecute `show cgnat history verify` antes de entregar una respuesta a una orden judicial, y antes de borrar el disco de un equipo.

:::

# Ver también

* [show cgnat: las preguntas del CGNAT](/s/wiki-es/doc/show-cgnat-las-preguntas-del-cgnat-LA41z4ngE8) — los demás `show cgnat`
* [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — lo que responde por el pasado
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
