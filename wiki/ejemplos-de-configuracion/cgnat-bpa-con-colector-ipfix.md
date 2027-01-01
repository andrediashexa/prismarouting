# CGNAT BPA con colector IPFIX

Este ejemplo atiende a un proveedor con más suscriptores que direcciones públicas. El pool entrega bloques de puertos bajo demanda, y cada asignación se exporta a un colector, que es la prueba de quién usaba qué puerto.


:::info
**En pocas palabras:** pool en `mode bpa` (bloques asignados bajo demanda) con exportación **IPFIX** activada. Cada suscriptor empieza con 64 puertos y crece hasta 512; el colector recibe un registro por bloque asignado y liberado.

:::

# El escenario

* **BPA** (*Bulk Port Allocation*) entrega bloques de puertos a medida que el suscriptor los necesita, en lugar de calcularlos por fórmula.
* **IPFIX** es el formato de los registros que envía el equipo; el **colector** es el servidor que los recibe y guarda.

Observe la flecha punteada hacia el colector: es la que, en BPA, guarda la prueba de quién usaba cada puerto.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        S["Suscriptores<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma</b><br/><small>pool dinámico<br/>203.0.113.0/29</small>"])
    C[("Colector IPFIX<br/><small>192.0.2.50</small>")]
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "enp1s0 · inside" --> P
    P -- "enp2s0 · outside<br/>dirección pública + puerto del bloque" --> U
    P -. "IPFIX por UDP: 1 registro<br/>por bloque asignado y liberado" .-> C
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class C ext
```

Cada suscriptor empieza con 64 puertos y recibe otro bloque solo cuando llena el que tiene, hasta 8 bloques (512 puertos). Los bloques libres vuelven al pool, y por eso 8 direcciones públicas atienden a 1.022 suscriptores.

# La configuración completa

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  logging udp 192.0.2.50 src 198.51.100.2
  logging enable
  pool dinamico
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/29
   block-size 64
   max-blocks 8
   ports 1024 65535
   policy interleaved
   mode bpa
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/29 next-hop blackhole description pool dinamico
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/29
 exit-address-family
 exit
```

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` / `enp2s0` | Suscriptores (`cgnat inside`) y upstream (`cgnat outside`) |
| `logging udp 192.0.2.50 src 198.51.100.2` | Hacia dónde van los registros IPFIX y con qué dirección de origen los envía el equipo |
| `logging enable` | Activa la exportación |
| `pool dinamico` | `mode bpa` con escalones de 64 puertos (`block-size 64`) y como máximo 8 bloques por suscriptor (`max-blocks 8`) |
| `router static` | La default por el upstream y la ruta `blackhole` del pool, que le da a BGP algo para anunciar |
| `router bgp 65000` | La sesión con el upstream, que anuncia el pool `203.0.113.0/29`, con `maximum-prefix 10000` como protección |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `192.0.2.50`  | La dirección de su colector IPFIX | Tiene que ser alcanzable desde el equipo; `src` es la dirección del equipo que ve el colector, y es obligatoria |
| `203.0.113.0/29` | Su prefijo público | `203.0.113.0/29` es una dirección de documentación |
| `block-size 64`, `max-blocks 8` | El piso y el tope de puertos por suscriptor | El suscriptor va de 64 a 512 puertos; por debajo de 256 puertos fijos, las aplicaciones con muchas conexiones empiezan a tener problemas |
| `interface`, redes, AS | Como en el [ejemplo determinístico](/s/wiki-es/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE) | La placa de gestión nunca entra en el CGNAT |


:::warning
**Sin colector, un pedido judicial queda sin respuesta.** En el modo `bpa` el equipo decide en el momento qué bloque recibe cada suscriptor, y el registro exportado es la única prueba. El `commit` **no** avisa si la exportación no está configurada: un pool `bpa` sin ella se acepta en silencio.

:::


:::info
En lugar de UDP, el transporte TCP (`logging tcp <ip-do-coletor>`, dentro de `cgnat`) evita perder registros cuando el colector cae.

:::

# Cómo aplicar


1. Entre en modo de configuración con `configure` y pegue el bloque completo.
2. Ejecute `commit check`, después `commit`. Con acceso remoto, use `commit confirmed 5`.
3. Ejecute `save` para grabar en disco.

# Cómo saber si salió bien

```
prisma> show cgnat pool
prisma> show cgnat logging
```

* `show cgnat pool` lista el pool `dinamico` en modo `bpa`, con el rango de puertos por suscriptor (de 64 a 512).
* `show cgnat logging` muestra el estado de la exportación y hacia dónde va: `state enabled` y la dirección del colector. Si no está habilitada, es el primer lugar donde mirar.


:::success
`show cgnat logging` dice `state enabled` y el colector está recibiendo un registro por bloque asignado y liberado.

:::

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — la configuración en pasos, con la pantalla de cada uno y el modo dinámico
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — el formato de los registros
* [Adónde van los registros: colector, transporte y custodia](/s/wiki-es/doc/adonde-van-los-registros-colector-transporte-y-retencion-mICkEG4K9V) — el colector, el transporte y la custodia
