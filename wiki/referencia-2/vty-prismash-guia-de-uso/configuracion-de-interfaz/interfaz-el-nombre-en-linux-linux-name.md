# Interfaz: el nombre en Linux (linux-name)

Esta página explica cómo ve el enrutamiento cada puerto del dataplane y cuándo necesita usted darle otro nombre. En la mayoría de los equipos, no hay nada que escribir.


:::info
**En pocas palabras:** toda interfaz que tiene un bloque `interface` entra en Linux con su propio nombre, sola. `linux-name` solo sirve para darle un nombre **diferente**, por ejemplo a una placa cuyo nombre tiene barras.

:::

# Dos mundos y el par que los une

El dataplane (la parte que reenvía los paquetes) y el sistema operativo son dos mundos, y el enrutamiento vive en el segundo. Lo que une los dos es el **par**: la interfaz con la que el kernel, `ip` y FRR (el programa de enrutamiento) ven el puerto del dataplane.

En el diagrama, observe que el enrutamiento nunca habla directamente con el puerto del dataplane: habla con el par.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph dp["Dataplane"]
        D(["<b>enp3s0</b><br/><small>reenvía los paquetes</small>"])
    end
    subgraph lx["Linux"]
        L["Par Linux<br/><small>enp3s0, o el linux-name</small>"]
        F["Enrutamiento (FRR)<br/>y el comando ip"]
    end
    D -- "el equipo crea el par<br/>con el mismo nombre" --> L
    L -- "el enrutamiento ve<br/>el puerto por aquí" --> F
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class D prisma
```

**Toda interfaz entra en Linux con su propio nombre, sola.** En cuanto una interfaz tiene un bloque `interface`, con cualquier cosa dentro (incluso solo un `no shutdown`), aparece en `ip` y en el enrutamiento con el mismo nombre.

* Esto vale para placa, subinterfaz, loopback y placa agregada con el equipo en marcha.
* La `enp3s0` del dataplane es la `enp3s0` de FRR.
* Nada de esto aparece en la configuración: no hay línea que escribir.

# Cuándo usar `linux-name`

El nombre es de Linux, y valen sus reglas: **como máximo 15 caracteres y ninguna barra**. Una placa que nadie nombró queda con la escritura que le da el dataplane, llena de barras, y esa Linux no la acepta. Para esa placa, y para quien quiere otro nombre, existe `linux-name`:

```
interface enp3s0
 linux-name vppwan0
 ipv4 address 200.150.0.1/24
 exit
```

Aquí el enrutamiento pasa a ver la `enp3s0` como `vppwan0`.

La línea solo aparece en la configuración en ese caso: cuando indica un nombre **diferente** del de la interfaz.

# Lo que se rechaza

Un nombre que Linux no acepta se rechaza, indicando por qué:

```
error: linux-name: 'GigabitEthernet0/12/0' cannot be a Linux interface name (15 characters, no '/')
```

* **Nombre ocupado:** el equipo no toma un nombre que Linux ya usa para otra cosa. Pedir el par con un nombre ocupado falla, y haría caer el `commit` completo.
* **Nombre demasiado largo para el enrutamiento:** un puerto con más de 16 caracteres (lo que recibe del dataplane una placa sin nombre) se rechaza en el `commit`, con el límite en la frase, antes de aplicar nada. En un equipo instalado esto no ocurre: toda placa reclamada lleva el nombre que tenía.

# Configuración guardada por una versión anterior

El par se **lee de vuelta** del equipo, no lo recuerda la VTY. Una configuración guardada por una versión anterior, que trae `linux-name enp3s0` en `interface enp3s0`, se lee normalmente. El próximo `save` graba el archivo sin la línea. El equipo sigue exactamente igual.

# Cómo saber si salió bien

`show interface <nombre>` muestra el par en la línea `linux`. En `show interface`, la columna `Linux` trae el par de cada interfaz.

# Próximo paso

* [Interfaz: shutdown y no](/s/wiki-es/doc/interfaz-shutdown-y-no-ZZ0oLkOMwA) — bajar un puerto y quitar un ajuste
