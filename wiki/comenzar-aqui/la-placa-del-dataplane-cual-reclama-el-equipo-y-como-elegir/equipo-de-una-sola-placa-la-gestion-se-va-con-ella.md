# Equipo de una sola placa: la gestión se va con ella

Esta página explica cómo queda la gestión en un equipo que tiene una sola placa, como la mayoría de las máquinas virtuales. Allí no existe una segunda placa. La regla lo resuelve sola: **la placa pasa al dataplane y la dirección de gestión se va con ella**, sin que usted escriba nada.

# Cómo funciona

El dataplane se queda con el puerto y mantiene, del lado de Linux, una interfaz emparejada con él. La dirección de gestión pasa a vivir en esa interfaz. Al equipo ya no se lo alcanza *al lado* del dataplane, sino *a través* de él.

Observe en el diagrama que su acceso de gestión entra por la misma placa que el tráfico y solo después llega a Linux:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    OP["Usted<br/><small>ssh de gestión</small>"]
    subgraph caixa["El equipo"]
        P(["<b>Dataplane</b><br/><small>se queda con la única placa</small>"])
        L["Linux<br/><small>interfaz emparejada<br/>192.0.2.10/24</small>"]
    end
    OP -- "llega por la placa,<br/>la misma MAC de antes" --> P
    P -- "entrega la gestión<br/>a la interfaz par" --> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

La placa mantiene la misma MAC en el cambio. Nada del otro lado del cable necesita volver a aprender nada.

# El camino de vuelta se calcula en el arranque

La dirección, la MAC y el gateway se leen de la placa en el arranque, en la ventana en que todavía es legible. Ese registro no sobrevive al arranque que lo calculó. Por eso nunca está viejo: un registro grabado en un `commit` describiría el equipo del día en que se escribió.

La ruta por defecto se repone en Linux junto con la dirección. Es la que mantiene al equipo alcanzable desde fuera de su propia subred.


:::warning
Si el equipo arranca con la placa entregada y **nada** del otro lado se quedó con ella, avisa en la consola en lugar de arrancar en silencio:

```
error: the card this box is reached on was handed over and nothing took it
    Linux no longer has enp3s0 and no interface the dataplane holds has
    52:54:00:12:34:56, so there is no pair for 192.0.2.10/24 to go on
    this box has no address and cannot be reached over the network until that
    is repaired from here
    'show hardware' says what the dataplane holds; 'no interface' under
    'system' > 'dataplane' gives the card back at the next start
    the card is named in this file:
    /etc/prisma-routing/tune.env
```

En ese estado el equipo no tiene dirección y solo se arregla por la consola.

:::

# Cómo saber si salió bien

Después del reinicio que entrega la placa al dataplane, el equipo sigue respondiendo en la misma dirección de gestión. `show hardware` dice que el dataplane se quedó con la placa porque es la única.

# Ver también

* [Elegir la placa del dataplane](/s/wiki-es/doc/elegir-la-placa-del-dataplane-vHXdKt1bXk)
* Vuelva a [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT)
