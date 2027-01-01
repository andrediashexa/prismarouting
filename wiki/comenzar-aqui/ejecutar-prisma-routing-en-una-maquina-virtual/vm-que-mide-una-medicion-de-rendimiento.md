# VM: qué mide una medición de rendimiento

Esta página explica por qué un número de rendimiento medido en una VM no dice cuánto reenvía el equipo.


:::info
**En pocas palabras:** en una VM usted mide el switch virtual del hipervisor, no el equipo. Use la VM para evaluar la funcionalidad. Mida el rendimiento de producción en una placa física.

:::

# El camino que usted está midiendo

Vea que, antes de llegar al dataplane, cada paquete pasa por el switch virtual del hipervisor:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G["Generador de tráfico"]
    subgraph host["Hipervisor"]
        S["Switch virtual<br/><small>límite de paquetes<br/>por segundo</small>"]
        subgraph vm["La VM"]
            P(["<b>Prisma</b><br/><small>placa virtual</small>"])
        end
    end
    G -- "paquetes" --> S
    S -- "entrega solo lo que<br/>puede por segundo" --> P
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

El costo del dataplane es por paquete. En una VM, lo que se agota primero es la cantidad de paquetes por segundo que el hipervisor entrega a la placa virtual.

| Qué se mide | Qué indica |
|-------------|------------|
| Paquetes por segundo | El límite real del camino: es lo que se agota primero |
| Bits por segundo con tramas pequeñas | Poco: el mismo límite de paquetes, con pocos bits en cada uno |
| Bits por segundo con tramas grandes | Más bits en el mismo número de paquetes. Por eso una medición con tramas grandes parece mejor, sin que el equipo haya cambiado |

El equipo en una VM sirve para evaluar la funcionalidad, la configuración y el comportamiento del CGNAT. El rendimiento de producción se mide en una placa física a la que el dataplane acceda directamente.

# Ver también

* [VM: placas de red virtuales](/s/wiki-es/doc/vm-placas-de-red-virtuales-azSZynO48E): la placa física pasada a la VM
* Vuelva a [Ejecutar Prisma Routing en una máquina virtual](/s/wiki-es/doc/ejecutar-prisma-routing-en-una-maquina-virtual-et1W8N6fwr)
