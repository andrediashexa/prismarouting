# CGNAT determinístico con un upstream en BGP

Este ejemplo atiende a un proveedor pequeño con suscriptores en `100.64.0.0/22`, un bloque público `/28` y un upstream que habla BGP. El bloque de cada suscriptor sale de una fórmula, así que el equipo no necesita grabar ningún registro de asignación.


:::info
**En pocas palabras:** dos placas (suscriptores y upstream), un pool en `mode deterministic`, la ruta default hacia el upstream y el anuncio del pool en BGP para que la respuesta sepa volver.

:::

# El escenario

* **Determinístico** significa que la dirección pública y el rango de puertos de cada suscriptor se calculan por fórmula: el mismo suscriptor siempre cae en el mismo lugar.
* **BGP** es el protocolo con el que el equipo le dice al upstream "el pool `203.0.113.0/28` está aquí".

Observe que el tráfico sale por la ruta default y vuelve porque el equipo anuncia el pool.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        S["Suscriptores<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma · AS 65000</b><br/><small>pool residencial<br/>203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        U["Upstream · AS 64500<br/><small>198.51.100.1</small>"]
    end
    S -- "enp1s0 · inside<br/>gateway 100.64.0.1" --> P
    P -- "enp2s0 · outside<br/>ruta default" --> U
    P -. "BGP: anuncia 203.0.113.0/28" .-> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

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
  pool residencial
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   policy interleaved
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 198.51.100.1 maximum-prefix 10000
 address-family ipv4 unicast
  network 203.0.113.0/28
 exit-address-family
 exit
```

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` | La placa de los suscriptores, con su gateway (`100.64.0.1/22`), lado de adentro del CGNAT (`cgnat inside`) |
| `interface enp2s0` | La placa del upstream, lado de afuera (`cgnat outside`) |
| `pool residencial` | Traduce `100.64.0.0/22` a `203.0.113.0/28`, con 512 puertos por suscriptor, de los puertos 1024 a 65535, `policy interleaved` y `mode deterministic`. `tcp-mss auto` ajusta el tamaño de los segmentos TCP |
| `router static` | La default hacia el upstream y la ruta `blackhole` del pool, que solo le da a BGP algo para anunciar |
| `router bgp 65000` | La sesión con el upstream (AS 64500), el anuncio del pool y el límite de 10000 prefijos (`maximum-prefix`) |
| Líneas que empiezan con `!` | Comentario |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp1s0`, `enp2s0` | Los nombres de sus placas (`show interface terse`) | **La placa de gestión nunca entra en el CGNAT**, ni como `inside` ni como `outside` |
| `100.64.0.0/22`, `100.64.0.1/22` | La red que su BNG u OLT entrega a los suscriptores, y su gateway | `100.64.0.0/10` es el espacio reservado para eso |
| `203.0.113.0/28` | Su prefijo público, que **no** puede estar configurado en ninguna placa | `203.0.113.0/28` es una dirección de documentación: no sale a internet |
| `198.51.100.0/30` | El enlace con su upstream | `.1` es el upstream y `.2` es el equipo |
| `65000`, `64500` | Su AS y el del upstream | El `maximum-prefix` protege al equipo de un vecino que filtra la tabla entera |
| `block-size 512` | Puertos por suscriptor, potencia de dos | 512 atiende el uso residencial común; la cuenta de cuántas direcciones necesita está en [¿Cuánta máquina y cuánta IP necesito?](/s/wiki-es/doc/cuanta-maquina-y-cuantas-ip-necesito-zpcHfJNODg) |


:::info
Si el upstream no habla BGP y prefiere una ruta estática hacia el pool, quite el bloque `router bgp` y la ruta `blackhole`. Pídale una ruta hacia `203.0.113.0/28` con próximo salto `198.51.100.2`.

:::

# Cómo aplicar


1. Entre en modo de configuración con `configure` y pegue el bloque completo. Las líneas que empiezan con `!` son comentario.
2. Ejecute `commit check`: valida sin aplicar y dice qué cambiaría.
3. Ejecute `commit` para aplicar. Si está trabajando a distancia, `commit confirmed 5` deshace solo en 5 minutos si usted no confirma.
4. Ejecute `save` para grabar en disco. Sin él, la configuración desaparece en el próximo arranque.

# Cómo saber si salió bien

```
prisma> show cgnat pool
prisma> show cgnat subscriber 100.64.0.5
prisma> show interface terse
```

* `show cgnat pool` lista el pool `residencial`, en modo determinístico.
* `show cgnat subscriber 100.64.0.5` devuelve la dirección pública y el rango de puertos de ese suscriptor. Si responde `not inside any configured pool`, ningún `inside` cubre esa dirección.
* `show interface terse` muestra `up` y `up` en las dos placas, con las direcciones.


:::success
El suscriptor de prueba recibe una dirección pública dentro de `203.0.113.0/28` y un rango de 512 puertos, y la sesión BGP con el upstream está establecida.

:::

# Ver también

* [Configurar el CGNAT paso a paso](/s/wiki-es/doc/configurar-el-cgnat-paso-a-paso-v0ecpO8lbt) — este ejemplo, paso a paso, con la pantalla que muestra el equipo en cada uno
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, políticas y todo lo demás que BGP acepta
