# NAT64: suscriptores solo IPv6 saliendo por el IPv4 público

Suscriptores que reciben solo IPv6 (FTTH o acceso móvil, con prefijo delegado) llegando a internet IPv4 por el mismo espacio público del CGNAT, dividido en bloques de puertos.

## Qué va a montar

```mermaid
flowchart LR
    S["Suscriptor solo IPv6<br/>2001:db8:1200::/48<br/>un /56 cada uno"] -->|"enp1s0 · inside<br/>2001:db8:ffff::1/64"| B["Prisma Routing<br/>pool NAT64<br/>203.0.113.0/29"]
    B -->|"enp2s0 · outside<br/>198.51.100.2/30"| U["Upstream<br/>198.51.100.1"]
    D["DNS64<br/>del proveedor"] -.->|"AAAA sintetizado<br/>en 64:ff9b:1::/48"| S
    U --> I["Internet IPv4"]
```

El suscriptor le pregunta a su resolvedor DNS64, que devuelve una dirección dentro del prefijo NAT64; el tráfico hacia esa dirección llega al equipo, que lo traduce a una dirección pública IPv4 y un puerto del bloque del suscriptor. El equipo **no** es el resolvedor: el DNS64 es suyo, y tiene que usar el mismo prefijo NAT64.

## La configuración completa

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

La ruta `blackhole` del prefijo NAT64 no atrapa tráfico de suscriptor, porque la traducción ocurre antes de la consulta de rutas: solo le da al BGP algo que anunciar. En un proveedor con BGP, anuncie el prefijo NAT64 y el pool público como en el [ejemplo determinístico](/s/wiki/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE).

## Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `2001:db8:1200::/48`, `subscriber-length 56` | los prefijos de los suscriptores y el tamaño del prefijo delegado a cada uno | ningún `prefix-inside` puede ser más largo que el `subscriber-length` |
| `64:ff9b:1::/48` | su prefijo NAT64 (RFC 6052: 32, 40, 48, 56, 64 o 96) | sin `nat64-prefix` vale `64:ff9b::/96`; el DNS64 necesita el **mismo** |
| `203.0.113.0/29`, `block-size 1024` | su espacio público y los puertos por bloque | 8 direcciones de 1024 puertos dan 504 lugares; la cuenta es la de un pool IPv4 |
| `2001:db8:ffff::2` | el próximo salto IPv6 de los suscriptores (el BNG o el router de acceso) | sin la ruta de vuelta hacia los prefijos de los suscriptores, la respuesta no llega |


:::warning
**Un pool NAT64 va en** `**nat**` **>** `**nat64**`**, no dentro de** `**cgnat**`**.** La forma antigua se rechaza en el `commit check`. Las interfaces, el logging y los timeouts siguen en `cgnat`, compartidos por los dos tipos de pool.

:::


:::info
`**ipv6 nd nat64**` **anuncia el prefijo a los CLAT (PREF64)**, para el 464XLAT de quien tiene aplicaciones solo IPv4. Sin la línea, el CLAT usa el prefijo bien conocido. El `commit check` rechaza la línea en una interfaz que no anuncia.

:::

## Cómo aplicar


1. `configure` y pegue el bloque completo.
2. `commit check`, después `commit`.
3. `save` graba en disco.
4. Configure el DNS64 de su resolvedor con el prefijo `64:ff9b:1::/48`.

# Cómo comprobar

```
prisma> show nat64 pool
prisma> show nat64 subscriber 2001:db8:1200:ab00::10
```

* `show nat64 pool` lista el pool, con la línea `inside6`. `no NAT64 pools configured` quiere decir que el pool no llegó al dataplane: vuelva al `commit check`.
* `show nat64 subscriber` con cualquier dirección del /56 de un suscriptor devuelve la dirección pública y su bloque.


:::success
El pool aparece en `show nat64 pool`, el suscriptor tiene el bloque correcto, y la traducción responde por su prefijo cuando navega hacia un destino IPv4.

:::

# Véase también

* [NAT64 — assinantes só IPv6 no mesmo espaço público](/s/wiki/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) — el paso a paso, los límites del pool NAT64, el par activo/standby y los registros
* [Configuração de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — los campos del pool
