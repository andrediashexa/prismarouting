# Reglas: qué placa toma el dataplane

Esta página explica qué placas de red entrega el equipo al dataplane, cuál queda con Linux, y cómo elegir a mano. Equivocarse aquí es la forma más común de que un equipo salga de la red.


:::info
**En pocas palabras:** el equipo toma todas las placas, menos una reservada a Linux (la de gestión informada en la instalación), y nunca la última. Para elegir a mano, use `system` > `dataplane` > `interface`. El cambio solo vale en el próximo arranque o con `system dataplane restart`.

:::

# Qué pasa con la placa tomada

El **DPDK** (la biblioteca que permite que el dataplane hable directo con la placa) le quita la placa a Linux. La placa que toma el dataplane deja de existir para el sistema. Lo que llegaba al equipo por ella pasa a llegar por el **par** que el dataplane mantiene del lado de Linux, llamado `linux_cp`.

Observe en el dibujo, en un equipo de una sola placa, cómo la gestión sigue llegando a Linux por el par.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    V["Usted, por SSH"]
    subgraph caixa["Equipo de una sola placa"]
        D(["<b>Dataplane</b><br/><small>tomó la placa enp1s0</small>"])
        P["Par linux_cp enp1s0<br/><small>misma dirección, MAC<br/>y gateway</small>"]
        L["Linux del equipo<br/><small>SSH, API, SNMP</small>"]
    end
    V -- "llega por la placa" --> D
    D -- "pasa el tráfico<br/>de gestión al par" --> P
    P -- "lo entrega a Linux,<br/>que responde" --> L
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class D prisma
```

# La regla automática

Sin que nadie configure nada:

* El equipo toma **todas** las placas de red que tiene, menos **una reservada a Linux**: la de la red de gestión que se informó en la instalación.
* Quien respondió `none` ahí, que es el valor por defecto del instalador, no reservó ninguna.
* La reserva nunca queda con la última placa. En un equipo de una sola placa, esa placa va al dataplane, y la dirección de gestión va con ella al par del lado de Linux, con la misma MAC y el mismo gateway.

El camino de vuelta (dirección, MAC y gateway) se lee **de la propia placa, en el arranque que la toma**, antes de que salga de Linux.

* Una placa cuyo camino de vuelta no puede leerse **no se toma**.
* Si el dataplane no logra arrancar, el equipo devuelve las placas al driver del kernel por sí solo.

`show hardware` indica qué placas tomó el equipo, cuál lleva la ruta por defecto, y por qué.

# Elegir la placa a mano

En una máquina con varias placas, en la que solo una lleva suscriptores, indique cuál en `system` > `dataplane`:

```
configure
system
dataplane
interface enp2s0
commit
```

* La placa nombrada se toma **sea cual sea la ruta que lleve**, y pasa a ser la única.
* Ya no hay rechazo en el prompt por ser la placa por la que usted está conectado: el equipo nuevo se configura en la consola, y es ahí donde se toma esa decisión.
* `no interface`, en el mismo lugar, le devuelve la elección al equipo (la regla automática de arriba).


:::warning
**El** `**commit**` **guarda la elección y no reinicia el dataplane.** La placa cambia de dueño en el próximo arranque, o con `system dataplane restart`. Los dos cortan el reenvío por algunos segundos y descartan el bloque de puertos de todos los suscriptores. El propio `commit` indica si la placa elegida es la que lleva su sesión. Elija la ventana.

:::

# Cómo saber si salió bien

Después del reinicio, `show hardware` indica que el dataplane tiene la placa elegida, y las demás aparecen con Linux.

# Próximo paso

[Reglas: recuperar un equipo que quedó inalcanzable](/s/wiki-es/doc/reglas-recuperar-un-equipo-que-quedo-inalcanzable-n2KZXOIqbF)
