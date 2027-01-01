# Dos upstreams en BGP, uno primario y uno de reserva

Este ejemplo atiende a un proveedor con dos enlaces de tránsito. El tráfico de los suscriptores sale por el primario y, si este cae, pasa solo al de reserva. El pool público se anuncia a los dos, con el camino por el de reserva más largo, para que internet prefiera el primario en la vuelta.


:::info
**En pocas palabras:** la **salida** la decide la **preferencia local** (200 en el primario, 100 en el de reserva). La **vuelta** la decide el **largo del camino**: hacia el de reserva, el pool va con su AS repetido tres veces.

:::

# El escenario

* La **preferencia local** (`local-preference`) es una nota que su equipo les da a las rutas recibidas: gana la mayor. Decide por dónde **sale** el tráfico.
* El **AS-path prepend** es repetir su AS en el anuncio, para que el camino parezca más largo. Internet prefiere los caminos cortos, así que esto decide por dónde **vuelve** el tráfico.

Observe que las dos flechas hacia los upstreams llevan decisiones diferentes: la ida por la nota, la vuelta por el camino.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        S["Suscriptores<br/><small>100.64.0.0/22</small>"]
    end
    P(["<b>Prisma · AS 65000</b><br/><small>pool 203.0.113.0/28</small>"])
    subgraph inet["Internet"]
        A["Upstream A · AS 64500<br/><small>primario</small>"]
        R["Upstream B · AS 64501<br/><small>reserva</small>"]
    end
    S -- "enp1s0 · inside" --> P
    P == "enp2s0 · salida preferida (local-pref 200)<br/>pool anunciado normal" ==> A
    P -- "enp3s0 · solo si A cae (local-pref 100)<br/>pool con 65000 repetido 3 veces" --> R
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

Internet solo pasa a usar el camino por B en la vuelta si el camino por A deja de existir.

# La configuración completa

```
interface enp1s0
 description assinantes
 ipv4 address 100.64.0.1/22
 cgnat inside
 no shutdown
 exit
interface enp2s0
 description upstream-a
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
interface enp3s0
 description upstream-b
 ipv4 address 192.0.2.2/30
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
 203.0.113.0/28 next-hop blackhole description pool residencial
 exit
ip prefix-list POOL seq 10 permit 203.0.113.0/28
route-map A-ENTRADA permit 10
 set local-preference 200
 exit
route-map B-ENTRADA permit 10
 set local-preference 100
 exit
route-map A-SAIDA permit 10
 match ip address prefix-list POOL
 exit
route-map B-SAIDA permit 10
 match ip address prefix-list POOL
 set as-path prepend 65000 65000 65000
 exit
router bgp 65000
 bgp router-id 198.51.100.2
 neighbor 198.51.100.1 remote-as 64500
 neighbor 192.0.2.1 remote-as 64501
 address-family ipv4 unicast
  network 203.0.113.0/28
  neighbor 198.51.100.1 route-map A-ENTRADA in
  neighbor 198.51.100.1 route-map A-SAIDA out
  neighbor 198.51.100.1 maximum-prefix 10000
  neighbor 192.0.2.1 route-map B-ENTRADA in
  neighbor 192.0.2.1 route-map B-SAIDA out
  neighbor 192.0.2.1 maximum-prefix 10000
 exit-address-family
 exit
```

No hay ruta default estática: viene de los dos vecinos, y gana la de preferencia local 200. Si su upstream no envía la default, pídala, o agregue `0.0.0.0/0 next-hop <endereço do upstream>` en `router static`.

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` / `enp2s0` / `enp3s0` | Suscriptores (`cgnat inside`) y los dos enlaces de tránsito (`cgnat outside`) |
| `nat` > `cgnat` > `pool residencial` | El pool determinístico de los suscriptores |
| `router static` con `blackhole` | La ruta del pool, que le da a BGP algo para anunciar |
| `ip prefix-list POOL` | Coincide solo con el prefijo del pool |
| `route-map A-ENTRADA` / `B-ENTRADA` | Le dan nota 200 a lo que viene de A y 100 a lo que viene de B |
| `route-map A-SAIDA` / `B-SAIDA` | Anuncian solo el pool; hacia B, con `set as-path prepend 65000 65000 65000` |
| `router bgp 65000` | Los dos vecinos, el `network` del pool, los route-maps de entrada y salida y el límite de 10000 prefijos por vecino (`maximum-prefix`) |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp2s0`, `enp3s0` | Las placas de los dos enlaces | Las dos llevan `cgnat outside`; la placa de gestión nunca entra en el CGNAT |
| `198.51.100.0/30`, `192.0.2.0/30` | La dirección de cada enlace | `.1` es el upstream y `.2` es el equipo |
| `65000`, `64500`, `64501` | Su AS y el de cada upstream |         |
| `203.0.113.0/28` | Su prefijo público | Una dirección de documentación no sale a internet |
| `local-preference 200` / `100` | Cuál enlace es el primario | Gana el mayor |
| Tres repeticiones del AS | Cuánto más largo es el camino por el de reserva | Tres suelen bastar; más que eso solo arriesga el filtro del upstream |


:::warning
**Quien manda sobre lo que sale es el upstream, no su equipo.** El prefijo anunciado tiene que ser suyo y de un tamaño que el upstream acepte (un `/24` o mayor suele pasar; un `/28`, casi nunca, en la internet pública). En producción, anuncie el bloque agregado que usted tiene registrado, y no solo el pedazo del pool.

:::

# Cómo aplicar


1. Entre en `configure` y pegue el bloque completo.
2. Ejecute `commit check`, después `commit`. Con acceso remoto, use `commit confirmed 5`.
3. Ejecute `save` para grabar en disco.

# Cómo saber si salió bien

```
prisma> show interface terse
prisma> show cgnat pool
```

* `show interface terse` muestra las tres placas `up`, con las direcciones.
* `show cgnat pool` lista el pool `residencial`, en modo determinístico.
* El estado de las dos sesiones BGP y la tabla de rutas están en [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx), con los comandos `show` de enrutamiento.


:::success
Las dos sesiones BGP están establecidas, la ruta default usada es la del upstream A, y al tumbar el enlace A el tráfico de los suscriptores pasa a B.

:::

# Ver también

* [CGNAT determinístico con un upstream en BGP](/s/wiki-es/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE) — el mismo escenario con un solo enlace
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, políticas y filtros
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — cada campo del pool
