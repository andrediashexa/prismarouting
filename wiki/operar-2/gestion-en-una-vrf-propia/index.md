# Gestión en una VRF propia

Esta página explica cómo poner la placa de gestión en una VRF propia. Así, la ruta default de la tabla principal queda libre para los suscriptores, y el equipo sigue respondiendo SSH, API y SNMP por el gateway de gestión. Es para quien va a poner un equipo en producción con una red de gestión separada del uplink, o ya lo puso y descubrió que la default de los suscriptores no se aplica.


:::info
**En pocas palabras:** una **VRF** es una tabla de rutas separada dentro del mismo equipo, como un segundo router lógico. Usted mueve la placa de gestión y sus rutas a la VRF `mgmt`. La tabla principal queda solo con lo que es de los suscriptores, y las dos defaults dejan de pelear.

:::

# Por qué separar

En la instalación, el equipo recibe una dirección de gestión y un **gateway**. Ese gateway es su ruta default, y queda en la tabla principal. Es la misma tabla en la que el dataplane (la parte que reenvía los paquetes) reenvía a los suscriptores.

Cuando usted escribe la default de los suscriptores en el enrutamiento (`router static`, `0.0.0.0/0 next-hop` hacia el upstream), las dos defaults compiten por la misma tabla. **Gana la del instalador**: entra en el Linux con mayor prioridad que cualquier ruta del enrutamiento. El resultado depende de la placa de gestión:

| Placa de gestión | Qué pasa con los suscriptores |
|------------------|-------------------------------|
| emparejada por el dataplane | el tráfico de los suscriptores sale por el gateway de **gestión** |
| solo del Linux   | la default del enrutamiento queda de lado, y el dataplane queda **sin ninguna default** para los suscriptores: el tráfico hacia internet se descarta |

La salida no es borrar la default del instalador: es el camino por el cual usted llega al equipo. La salida es sacar la gestión de la tabla principal. La placa de gestión y sus rutas van a una VRF propia, y la tabla principal queda solo con lo que es de los suscriptores.

Observe en el dibujo que cada lado tiene su propia default.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ger["Red de gestión"]
        NOC["NOC<br/><small>198.51.100.0/24</small>"]
        GW["Gateway de gestión<br/><small>192.0.2.1</small>"]
    end
    A["Suscriptores"]
    P(["<b>Prisma</b><br/><small>gestión: VRF mgmt, tabla 100<br/>suscriptores: tabla principal</small>"])
    subgraph inet["Internet"]
        UP["Upstream<br/><small>203.0.113.254</small>"]
    end
    NOC -- "SSH, API, SNMP" --> GW
    GW -- "llega por la placa<br/>de gestión" --> P
    A -- "tráfico de los<br/>suscriptores" --> P
    P -- "sigue la default<br/>de la tabla principal" --> UP
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
```

# Antes de empezar: cuál es su placa de gestión

La configuración es la misma para los dos tipos de placa. Pero lo que el equipo hace por debajo es distinto, y lo que acepta el bloque de la interfaz también:

| La placa de gestión es… | Dónde aparece | Qué acepta su bloque `interface` |
|-------------------------|---------------|--------------------------------|
| **emparejada por el dataplane**: el equipo tomó la placa, y la dirección de gestión vive en el par Linux que el dataplane mantiene para ella (equipo de una sola placa, o placa nombrada en `system` > `dataplane`) | en `show interface`, como puerto del dataplane | `vrf` y el resto del bloque, como cualquier interfaz |
| **solo del Linux**: la placa reservada para el Linux en la instalación; en una máquina virtual, normalmente una virtio junto a las placas que toma el dataplane | en `show hardware`, debajo de `Reserved for Linux:` | solo `vrf`                     |

En una placa solo del Linux, la dirección, la MTU y la descripción siguen siendo del Linux. La dirección queda donde la puso el instalador, en `/etc/network/interfaces.d/prisma-routing`, y el `commit check` rechaza cualquier cosa además de `vrf` en su bloque.


:::info
**Placa solo del Linux: a partir de la 0.155.19.** Hasta la 0.155.18, el `commit` pasaba el `commit check` y fallaba al aplicar (`the dataplane does not have it`). En un equipo más antiguo, actualice antes de seguir esta página.

:::

# Guía

| Página | Qué responde |
|--------|--------------|
| [Gestión en VRF: escribir la configuración](/s/wiki-es/doc/gestion-en-vrf-escribir-la-configuracion-ZYQgkEkAbI) | Las líneas de la configuración y lo que rechaza el `commit check` |
| [Gestión en VRF: aplicar y verificar](/s/wiki-es/doc/gestion-en-vrf-aplicar-y-verificar-cbattxX7mS) | `commit confirmed`, `save` y las tres verificaciones |
| [Gestión en VRF: lo que llega, lo que sale y el arranque](/s/wiki-es/doc/gestion-en-vrf-lo-que-llega-lo-que-sale-y-el-arranque-tkvhiOntiY) | Por dónde sale cada tipo de tráfico del equipo, el cuidado con el IPFIX por UDP y lo que rehace el arranque |
