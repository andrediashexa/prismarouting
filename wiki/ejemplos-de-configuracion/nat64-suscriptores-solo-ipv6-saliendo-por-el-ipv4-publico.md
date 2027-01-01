# NAT64: suscriptores solo IPv6 saliendo por el IPv4 público

Este ejemplo atiende a suscriptores que reciben solo IPv6 (FTTH o acceso móvil, con prefijo delegado) y necesitan llegar a la internet IPv4. Salen por el mismo espacio público del CGNAT, dividido en bloques de puertos.


:::info
**En pocas palabras:** el **DNS64** del proveedor les devuelve a los suscriptores direcciones IPv6 "sintetizadas" dentro del prefijo NAT64. El tráfico hacia esas direcciones llega a Prisma, que lo traduce a una dirección pública IPv4 y a un puerto del bloque del suscriptor.

:::

# El escenario

* **NAT64** es la traducción de IPv6 a IPv4: el suscriptor habla IPv6, el destino solo habla IPv4.
* **DNS64** es un resolvedor DNS que, para un sitio solo IPv4, inventa una respuesta IPv6 (AAAA) juntando el prefijo NAT64 con la dirección IPv4 del sitio.
* **CLAT/464XLAT** es la pieza en el CPE o en el celular que permite que las aplicaciones solo IPv4 funcionen en una red solo IPv6.

Observe que el DNS64 no es Prisma: es suyo, y debe usar el mismo prefijo NAT64 que el equipo.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red (solo IPv6)"]
        S["Suscriptor<br/><small>un /56 de 2001:db8:1200::/48</small>"]
        D[("DNS64 del proveedor")]
    end
    P(["<b>Prisma</b><br/><small>pool NAT64<br/>203.0.113.0/29</small>"])
    subgraph inet["Internet IPv4"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    S -- "pregunta el nombre" --> D
    D -. "responde un AAAA<br/>en 64:ff9b:1::/48" .-> S
    S -- "IPv6 hacia el prefijo NAT64<br/>(enp1s0, inside)" --> P
    P -- "IPv4 pública + puerto del bloque<br/>(enp2s0, outside)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class D ext
```

# La configuración completa

```
interface enp1s0
 description assinantes-ipv6
 ipv6 address 2001:db8:ffff::1/64
 cgnat inside
 no ipv6 nd suppress-ra
 ipv6 nd nat64 64:ff9b:1::/48
 no shutdown
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 nat64
  pool v6
   prefix-inside 2001:db8:1200::/48
   subscriber-length 56
   nat64-prefix 64:ff9b:1::/48
   prefix-outside 203.0.113.0/29
   block-size 1024
   exit
  exit
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 64:ff9b:1::/48 next-hop blackhole description prefixo NAT64
 203.0.113.0/29 next-hop blackhole description pool NAT64
 2001:db8:1200::/48 next-hop 2001:db8:ffff::2 description assinantes
 exit
```

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` | El lado de los suscriptores IPv6 (`cgnat inside`). `no ipv6 nd suppress-ra` activa los anuncios de enrutador; `ipv6 nd nat64 64:ff9b:1::/48` incluye en ellos el prefijo NAT64 (PREF64) para los CLAT |
| `interface enp2s0` | El lado de afuera, IPv4, hacia el upstream (`cgnat outside`) |
| `nat` > `nat64` > `pool v6` | El pool NAT64: los prefijos de los suscriptores (`prefix-inside`), el tamaño del prefijo de cada suscriptor (`subscriber-length 56`), el prefijo NAT64, el espacio público y los puertos por bloque |
| `router static`, `0.0.0.0/0` | La salida IPv4 por el upstream |
| `64:ff9b:1::/48` y `203.0.113.0/29` en `blackhole` | Rutas "de mentira" que solo le dan a BGP algo para anunciar (vea abajo) |
| `2001:db8:1200::/48 next-hop 2001:db8:ffff::2` | La ruta de vuelta hacia los prefijos de los suscriptores |

La ruta `blackhole` del prefijo NAT64 no retiene tráfico de suscriptores, porque la traducción ocurre antes de la consulta de ruta: solo le da a BGP algo para anunciar. En un proveedor con BGP, anuncie el prefijo NAT64 y el pool público como en el [ejemplo determinístico](/s/wiki-es/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE).

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `2001:db8:1200::/48`, `subscriber-length 56` | Los prefijos de los suscriptores y el tamaño del prefijo delegado a cada uno | Ningún `prefix-inside` puede ser más largo que el `subscriber-length` |
| `64:ff9b:1::/48` | Su prefijo NAT64 (RFC 6052: 32, 40, 48, 56, 64 o 96) | Sin `nat64-prefix` vale `64:ff9b::/96`; el DNS64 necesita el **mismo** |
| `203.0.113.0/29`, `block-size 1024` | Su espacio público y los puertos por bloque | 8 direcciones de 1024 puertos dan 504 lugares; la cuenta es la de un pool IPv4 |
| `2001:db8:ffff::2` | El próximo salto IPv6 de los suscriptores (el BNG o el enrutador del acceso) | Sin la ruta de vuelta hacia los prefijos de los suscriptores, la respuesta no llega |


:::warning
**Un pool NAT64 va en** `**nat**` **>** `**nat64**`**, no dentro de** `**cgnat**`**.** La forma antigua se rechaza en el `commit check`. Las interfaces, el logging y los timeouts siguen en `cgnat`, compartidos por los dos tipos de pool.

:::


:::info
`**ipv6 nd nat64**` **anuncia el prefijo a los CLAT (PREF64)**, para el 464XLAT de quien tiene aplicaciones solo IPv4. Sin la línea, el CLAT usa el prefijo bien conocido. El `commit check` rechaza la línea en una interfaz que no anuncia.

:::

# Cómo aplicar


1. Entre en `configure` y pegue el bloque completo.
2. Ejecute `commit check`, después `commit`.
3. Ejecute `save` para grabar en disco.
4. Configure el DNS64 de su resolvedor con el prefijo `64:ff9b:1::/48`.

# Cómo saber si salió bien

```
prisma> show nat64 pool
prisma> show nat64 subscriber 2001:db8:1200:ab00::10
```

* `show nat64 pool` lista el pool, con la línea `inside6`. `no NAT64 pools configured` significa que el pool no llegó al dataplane: vuelva al `commit check`.
* `show nat64 subscriber` con cualquier dirección del /56 de un suscriptor devuelve su dirección pública y su bloque.


:::success
El pool aparece en `show nat64 pool`, el suscriptor tiene el bloque correcto, y la traducción responde por su prefijo cuando navega hacia un destino IPv4.

:::

# Ver también

* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) — el paso a paso, los límites del pool NAT64, el par activo/standby y los registros
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — los campos del pool
