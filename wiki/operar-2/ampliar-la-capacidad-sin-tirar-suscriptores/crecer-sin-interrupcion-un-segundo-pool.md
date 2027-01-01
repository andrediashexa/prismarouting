# Crecer sin interrupción: un segundo pool

Esta página muestra cómo agregar capacidad sin tirar a nadie: en lugar de hacer crecer el pool existente, usted crea un segundo pool para un rango nuevo de suscriptores.


:::info
**En pocas palabras:** un pool se elige por el **prefijo interno** del suscriptor. Un pool nuevo, que sirve otro rango interno, tiene su propio mapeo y no toca el existente. Los suscriptores nuevos se aprovisionan en el rango nuevo.

:::

# Cómo funciona

Observe en el diagrama que cada rango interno de suscriptores va a su propio pool, y el pool antiguo sigue con el mismo mapeo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        A["Suscriptores antiguos<br/><small>100.64.0.0/22</small>"]
        B["Suscriptores nuevos<br/><small>100.64.4.0/22</small>"]
    end
    subgraph caixa["Prisma"]
        P1(["<b>pool residencial</b><br/><small>sin tocar</small>"])
        P2(["<b>pool residencial-2</b><br/><small>la capacidad nueva</small>"])
    end
    subgraph inet["Internet"]
        O1["Prefijo público actual"]
        O2["Prefijo público nuevo"]
    end
    A -- "elegido por el prefijo interno" --> P1
    B -- "elegido por el prefijo interno" --> P2
    P1 -- "el mismo mapeo de antes" --> O1
    P2 -- "mapeo propio" --> O2
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P1,P2 prisma
```

La configuración queda así:

```
nat
 cgnat
  pool residencial      ← sin tocar, mantiene el mapeo
   prefix-inside 100.64.0.0/22
   prefix-outside 200.150.0.16/28
   exit
  pool residencial-2    ← la capacidad nueva
   prefix-inside 100.64.4.0/22
   prefix-outside 45.170.16.0/26
   exit
  exit
 exit
```

# Paso a paso


1. Reserve un rango interno nuevo, que no se superponga con el del pool existente.
2. Cree el pool nuevo con ese rango interno y el prefijo público nuevo, como en el ejemplo de arriba.
3. Aprovisione a los suscriptores **nuevos** en el rango interno del pool nuevo, a medida que llegan.

# Reglas que lo acompañan

* Los suscriptores existentes **no deben** moverse entre los pools mientras están en servicio: mover uno es el mismo remapeo, un cliente a la vez.
* Los dos pools conviven indefinidamente. **No hay requisito de fusionarlos**, y fusionarlos después es exactamente la interrupción que esto evitó.
* Cada pool tiene su propio registro de auditoría, así que una respuesta sobre un suscriptor nombra el pool que lo atendió.
* En un pool dinámico vale el mismo camino, por el mismo motivo: el pool nuevo tiene sus propios bloques y el existente no se reconstruye.

El costo es dividir el espacio de direcciones con anticipación y llevar dos pools en lugar de uno. Es el precio de no desconectar a todo el mundo, y suele ser barato.

## ¿Y las VRF?

Los equipos multicliente tienen una tercera opción: atar pools a **VRF** (tablas de enrutamiento separadas dentro del mismo equipo), para que un mismo rango interno sea servido por dos pools sin superposición. Eso resuelve la separación entre clientes, no la capacidad: dos pools en la misma VRF siguen sin poder reclamar el mismo rango.

# Cómo saber si salió bien

```
show cgnat pool
show cgnat subscriber <ip de cada pool>
show cgnat history
```

Los dos pools aparecen con la definición esperada, y un suscriptor de cada uno devuelve el bloque previsto. Un suscriptor antiguo sigue con el mismo bloque de antes.

# Ver también

* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) — la visión general
