# Cuántas placas de red

Esta página explica cuántas placas de red necesita el equipo y qué cambia entre tener una o dos. La diferencia no es el rendimiento: es dónde queda la gestión.


:::info
**En pocas palabras:** una placa ya sirve. Con dos, y la gestión indicada en la instalación, reiniciar el dataplane no tumba su sesión.

:::

# Una placa o dos

El **dataplane** es la parte del equipo que reenvía los paquetes. Reclama todas las placas menos la que se indicó como red de gestión en la instalación, y nunca la última.

* **Una placa** es como la mayoría de la gente conoce este producto: una máquina virtual con una placa virtual. El dataplane se queda con el puerto y la dirección de gestión se va con él, a la interfaz que el dataplane mantiene emparejada con ese puerto del lado de Linux. El equipo deja de alcanzarse *al lado* del dataplane y pasa a alcanzarse *a través* de él, con la misma MAC. Nada del otro lado del cable necesita volver a aprender.
* **Dos placas** es el formato de un appliance en el rack. Con una gestión indicada, la gestión queda **al lado** del dataplane.

Vea en el diagrama por dónde pasa su sesión de gestión en cada caso:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    G1["Su sesión<br/>de gestión"]
    G2["Su sesión<br/>de gestión"]
    subgraph uma["Equipo de una placa"]
        D1(["<b>Dataplane</b>"])
        L1["Linux<br/><small>interfaz par</small>"]
    end
    subgraph duas["Equipo de dos placas"]
        D2(["<b>Dataplane</b><br/><small>placa de los suscriptores</small>"])
        L2["Linux<br/><small>placa de gestión</small>"]
    end
    G1 -- "pasa a través<br/>del dataplane" --> D1
    D1 --> L1
    G2 -- "llega directo,<br/>al lado del dataplane" --> L2
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class D1,D2 prisma
```

Con una sola placa, reiniciar el dataplane (o reiniciar el equipo) tumba también la sesión. El equipo vuelve a ser alcanzable cuando el dataplane arranca, sin que nadie escriba nada en la consola.

| Placas | Qué hace el equipo | Qué paga usted |
|--------|--------------------|----------------|
| 1      | Entrega la placa al dataplane y lleva la dirección de gestión al par | Reiniciar el dataplane tumba la sesión de gestión hasta que vuelva |
| 2 o más, con gestión indicada en la instalación | Se queda con todas menos la de gestión | Nada           |
| 2 o más, con gestión `none` | Se queda con todas. La dirección de gestión, si la hay, va al par de la placa que la tenía | Lo mismo que el equipo de una placa |

# Placa agregada con el equipo encendido

Una placa puesta en la máquina con el equipo funcionando (en una máquina virtual, una placa agregada por el hipervisor) reenvía **de inmediato**, sin reiniciar nada, si la regla del arranque la reclamaría.

* Entra con el nombre que le dio Linux y se configura en la VTY como cualquier otra.
* `show interface` avisa que está en un modo provisional.
* `system dataplane restart`, en la ventana que usted elija, pasa esa placa al modo definitivo.


:::warning
`system dataplane restart` cuesta las sesiones de todos los suscriptores y algunos segundos sin reenviar. La pantalla lo dice antes de actuar.

:::

# La placa tiene que ser un dispositivo PCI

El dataplane toma el puerto por su dirección PCI. Una interfaz que **no** tiene dirección PCI no se puede entregar: `lo`, un bridge, un bond y un veth no la tienen.

En ese caso el equipo escribe `no-pci` en el archivo del dataplane, arranca, enruta, responde, y no reenvía nada. La autoprueba de arranque lo dice, en lugar de dejar que usted lo descubra por el contador detenido.

# Ver también

* [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT): cómo verificar y elegir la placa
* Vuelva a [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd)
