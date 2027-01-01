# SD-WAN: selección de camino por calidad del enlace

Esta página muestra cómo hacer que el equipo mida la pérdida, la latencia y el jitter de cada túnel y saque el tráfico de un camino malo antes de que caiga, devolviéndolo cuando el camino se recupera, sin oscilar en el límite. Es para quien ya tiene una sucursal unida al hub por dos o más túneles con eBGP.


:::info
**En pocas palabras:** usted activa la medición en cada túnel (`quality probe`) y define límites. Cuando un túnel pasa el límite durante un tiempo, sus rutas pierden preferencia en BGP, y el tráfico va por el otro. Nada se retira: con todos malos, el tráfico queda en el menos malo.

:::

Esta página parte del diseño de [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun): túneles, eBGP con un AS por sitio y la política `OVERLAY-IN`/`OVERLAY-OUT`. El BFD sigue diciendo cuándo un camino está **muerto**; la calidad solo ordena los caminos que están **vivos**.

Tres términos:

* **Pérdida**: el porcentaje de sondas que no volvieron.
* **Latencia**: el tiempo medio de ida y vuelta, en milisegundos.
* **Jitter**: cuánto varía ese tiempo de una sonda a la siguiente.

# Cómo funciona

El diagrama muestra una sucursal con dos túneles hasta el hub. El `tun1` pasó el límite de latencia: sus rutas pierden preferencia, y el tráfico va por `tun0`.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    F(["<b>Sucursal Prisma</b><br/><small>una sonda cada 100 ms<br/>en cada túnel</small>"])
    subgraph caminhos["Dos caminos hasta el hub"]
        T0["tun0 por la WAN 1<br/><small>dentro de los límites: good</small>"]
        T1["tun1 por la WAN 2<br/><small>latencia por encima del límite</small>"]
    end
    H(["<b>Hub</b><br/><small>responde a las sondas solo</small>"])
    F -- "rutas con local-preference 100<br/>el tráfico va por aquí" --> T0
    F -. "degradado: local-preference 99,<br/>AS repetido y comunidad 65535:0" .-> T1
    T0 --> H
    T1 -.-> H
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class F,H prisma
```

* **Un camino es un túnel.** Una sucursal con dos WAN tiene un túnel por WAN hasta el hub; cada uno se mide por separado.
* **Se mide todo el tiempo**: una sonda cada 100 ms, y las cifras son de los últimos 5 segundos (50 sondas: una perdida es 2 %).
* **Para cambiar, el camino tiene que estar malo (o bueno de nuevo) durante un tiempo de espera.** Para volver, tiene que quedar por debajo del límite menos un margen, la **histéresis**. Eso es lo que evita oscilar en el límite.
* **Nada se retira.** Un camino malo sigue llevando tráfico cuando no hay otro mejor, y con todos malos el tráfico queda en el menos malo.

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Calidad del enlace: medir un túnel](/s/wiki-es/doc/calidad-del-enlace-medir-un-tunel-7XmwjjPAtJ) | Las sentencias `quality`, los límites y los valores por defecto |
| [Calidad del enlace: qué hace la degradación en BGP](/s/wiki-es/doc/calidad-del-enlace-que-hace-la-degradacion-en-bgp-yt8IkiDead) | `local-preference`, prepend, la comunidad `65535:0` y los límites del hub |
| [Calidad del enlace: ver, medir el tiempo y verificar](/s/wiki-es/doc/calidad-del-enlace-ver-medir-el-tiempo-y-verificar-2PQx1eCsGF) | Las pantallas, el log, SNMP y API, y cuánto tarda el cambio |

# Ver también

* [SD-WAN: hub y sucursales con BGP](/s/wiki-es/doc/sd-wan-hub-y-sucursales-con-bgp-CQJhMQgfun): el diseño en el que se apoya esta página
* [Túneles GRE e IPIP](/s/wiki-es/doc/tuneles-gre-e-ipip-yWOBnXRzat): los túneles
* [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN): la política de importación por la que pasa la degradación
