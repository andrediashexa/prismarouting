# Montar un par activo/standby

Esta página muestra cómo poner dos equipos Prisma Routing sosteniendo la misma dirección de servicio, uno activo y otro de reserva, y cómo probar que la conmutación funciona antes de necesitarla. Es para quien ya tiene los dos equipos instalados y reenviando. El porqué de cada elección está en [Alta disponibilidad](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49).


:::info
**El par preserva la dirección, no la conexión.** No existe sincronización de sesiones: las conexiones en curso se caen en la conmutación, como en cualquier NAT.

* En un pool **determinístico**, el suscriptor vuelve con la **misma dirección pública y el mismo bloque de puertos**, porque el bloque es una fórmula de la configuración.
* En un pool **BPA** (asignación dinámica), el equipo que asume no sabe qué bloques había entregado el otro: el suscriptor recibe **un bloque nuevo**, asignado y registrado por el equipo que asumió.

:::

# Cómo funciona el par

Los dos equipos usan **VRRP**, un protocolo en el que dos routers comparten una dirección de gateway "virtual". El que tiene la mayor prioridad es el **maestro** y responde por esa dirección; el otro queda de reserva (**backup**) escuchando los anuncios. Si los anuncios se detienen, la reserva asume la dirección.

Observe en el dibujo que los suscriptores y el upstream nunca cambian de gateway: lo que cambia es el equipo que responde por él.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    S["Suscriptores<br/><small>gateway 100.64.3.254</small>"]
    subgraph par["Par activo/standby"]
        A(["<b>Equipo A</b><br/><small>prioridad 200, maestro</small>"])
        B(["<b>Equipo B</b><br/><small>prioridad 100, reserva</small>"])
    end
    U["Upstream<br/><small>apunta a 198.51.100.1</small>"]
    S -- "usa la dirección virtual" --> A
    S -. "si A falla, la misma<br/>dirección pasa a B" .-> B
    A -- "tráfico traducido" --> U
    B -. "asume en cerca<br/>de 3,5 s" .-> U
    A <-. "anuncios VRRP<br/>cada segundo" .-> B
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class A,B prisma
```

# Los nombres en los ejemplos

* El equipo **A** es el que debe quedarse con el servicio; el equipo **B** es la reserva.
* `enp1s0` es el puerto interno (suscriptores) y `enp2s0` el puerto externo (upstream). Reemplácelos por los nombres de sus equipos.

Los nombres de los puertos no necesitan ser iguales en los dos: el par se empareja por el número del router virtual y por la dirección, nunca por el nombre de la interfaz.

# Guía

| Pasos | Página | Qué responde |
|-------|--------|--------------|
| 1 y 2 | [Par: pools iguales y VRRP en los dos puertos](/s/wiki-es/doc/par-pools-iguales-y-vrrp-en-los-dos-puertos-LeEpprMRnE) | Lo que tiene que ser igual en los dos equipos, y las líneas `vrrp` de cada uno |
| 3 y 4 | [Par: commit, save y la copia del peer.conf](/s/wiki-es/doc/par-commit-save-y-la-copia-del-peerconf-Aun8heogeb) | Lo que rechaza el `commit check`, y cómo un equipo pasa a conocer al otro |
| 5 a 7 | [Par: verificar el par](/s/wiki-es/doc/par-verificar-el-par-ED96mI4eIR) | `show cgnat ha`, `show interface` y el autotest de arranque |
| 8 y 9 | [Par: cambiar pools y volver al maestro](/s/wiki-es/doc/par-cambiar-pools-y-volver-al-maestro-4O8811ThcI) | `commit diverge` en una ampliación, y el `preempt` |
| 10    | [Par: probar la conmutación](/s/wiki-es/doc/par-probar-la-conmutacion-z7vEaEZqi6) | La prueba en ventana que demuestra el par antes de necesitarlo |

# Cómo saber si salió bien

En los dos equipos:

```
show cgnat ha
```


:::success
Un equipo con `master, holding the address` y el otro con `backup` en cada router virtual; en la sección del par, `every virtual router this box carries has one on the peer with the same id, the same address and a different priority`; al final, `the two boxes map every subscriber to the same public address and the same port block`; y la fecha en `copied` posterior al último cambio del otro equipo. En la consola del arranque, la línea `[ ok ] every virtual router the saved configuration names is on the dataplane`.

:::
