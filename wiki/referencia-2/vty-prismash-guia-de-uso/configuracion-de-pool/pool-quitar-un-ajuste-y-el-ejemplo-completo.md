# Pool: quitar un ajuste y el ejemplo completo

Cómo quitar un ajuste de un pool con `no`, y un ejemplo completo. Esta página forma parte de [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA).

# Quitar un ajuste: `no`

Dentro del bloque, `no <ajuste>` quita el ajuste. `no ?` lista lo que se puede quitar, y `?` después de la palabra sigue ofreciendo el argumento:

```
prisma# [edit nat / cgnat / pool residencial] no ?
  alg                  stop choosing for one ALG; the pool takes the device default again
  block-stride         let the pool place a subscriber's extra blocks wherever it has one free
  bypass               stop excluding a prefix from translation
  filter               go back to endpoint-independent filtering
  forward              remove one inbound port forward
  initial-allocation   a new subscriber starts with one block again
  max-blocks           go back to one block per subscriber
  max-session-rate     no per-subscriber session rate cap
  max-sessions         no per-subscriber session cap
  nat64-prefix         go back to the well-known 64:ff9b::/96
  outside-vrf          leave translated traffic where it was
  ports                go back to the device's own port range
  prefix-inside        remove one subscriber prefix
  prefix-list-inside   stop taking the subscribers from a prefix-list
  prefix-list-outside  stop taking the public addresses from a prefix-list
  prefix-outside       remove one public prefix
  reserve              give the reserved blocks back to the formula; this too re-maps subscribers
  subscriber-length    no subscriber length; an IPv6 inside needs one
  tcp-mss              stop clamping the MSS
  timeout              stop overriding one timeout; the pool inherits the global again
  utilisation-alarm    stop alarming on block utilisation
  vrf                  serve every VRF again
```

Quitar un timeout, un ALG o un límite **no es lo mismo que ajustarlo al valor predeterminado**: el pool vuelve a **heredar** el global, y la línea desaparece de la configuración en lugar de aparecer en ella con un número. Un `timeout udp 300` global cambiado después pasa a valer de nuevo para el pool.

## Pool NAT64: suscriptores solo IPv6 saliendo por el IPv4 público

Un pool con `prefix-inside` IPv6 es un pool NAT64 (RFC 6146): el suscriptor que solo tiene IPv6 alcanza servidores IPv4 por el mismo pool público, repartido en bloques de puertos como en el CGNAT IPv4. El suscriptor es el **prefijo delegado**, no una dirección: un /128 dentro de un /64 cambia con las extensiones de privacidad, y el prefijo es lo que RADIUS asigna a una persona.

```
nat
 nat64
  pool v6
   prefix-inside 2001:db8:1200::/40
   subscriber-length 56
   nat64-prefix 64:ff9b:1::/48
   prefix-outside 203.0.113.0/29
   block-size 2048
   exit
```

Cada /56 de `2001:db8:1200::/40` recibe un bloque de 2048 puertos mediante la misma fórmula del modo determinístico. El suscriptor habla con `64:ff9b:1:c000:2:200::` y el servidor `192.0.2.2` ve la dirección pública y un puerto del bloque de ese suscriptor. Con el prefijo conocido `64:ff9b::/96` (el predeterminado), las direcciones IPv4 no globales (privadas, de documentación, de laboratorio) no son alcanzables, como manda la RFC 6052.

`subscriber-length` y `nat64-prefix` son campos de **mapeo**: cambiar cualquiera de ellos reconstruye el pool.

**Atención:** el pool NAT64 queda en `nat` > `nat64`, no en `cgnat`. Escrito dentro de `cgnat`, como en las versiones 0.150.0 a 0.150.11, se rechaza en el `commit check` y al cargar el archivo guardado, con la forma nueva en el mensaje: reescriba el pool en `nat64` antes de actualizar el equipo. En `nat64` solo existen pools; las interfaces, el logging, los timeouts y la memoria siguen en `cgnat`, y valen para los dos tipos de pool. Un nombre de pool es un único pool, en los dos niveles. Para ver solo NAT64 están `show nat64 pool`, `show nat64 subscriber <IPv6>`, `show nat64 translation <público> <puerto>` y `clear nat64 subscriber <IPv6>`; `show cgnat` sigue mostrando todo el equipo, NAT44 y NAT64.

**Determinístico o BPA.** En `mode bpa`, con `max-blocks`, `initial-allocation` y `block-stride`, el pool NAT64 asigna bloques bajo demanda como un pool IPv4, y cada asignación y liberación sale en el log nombrando al suscriptor por el prefijo delegado (vea [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy)). Los demás ajustes del pool valen en un pool NAT64 como en un pool IPv4 (`reserve`, `tcp-mss`, `vrf` y `outside-vrf`, `max-sessions`, `max-session-rate`, `utilisation-alarm`, timeouts y `filter`), con dos diferencias. El `tcp-mss auto` queda 20 bytes por debajo del de un pool IPv4, porque el encabezado IPv6 del lado del suscriptor es 20 bytes mayor. Y el `vrf` de un pool NAT64 es una tabla IPv6: dos clientes pueden tener el mismo prefijo interno en VRF diferentes, cada uno con su pool.

**Reenvío de puertos hacia un host IPv6.** En un pool NAT64 el `forward` apunta a un host del prefijo del suscriptor, y quien está en la internet IPv4 alcanza ese host por el puerto público:

```
forward tcp 12000 to 2001:db8:1200:ab00::10 8080
```

El puerto público debe estar en el bloque del propio suscriptor, como en un pool IPv4. Un segundo host del mismo prefijo con el mismo puerto privado se rechaza.

**ALG en un pool NAT64:** solo `ftp`, que traduce el `EPSV` y el `EPRT` de un cliente IPv6 al `PASV` y al `PORT` de un servidor IPv4 (RFC 6384), y que en un pool NAT64 viene **desactivado** hasta que usted escriba `alg ftp on` (vea [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu)).

**Rechazados en un pool NAT64:** `bypass`, para siempre (un paquete IPv6 hacia el prefijo NAT64 solo llega a IPv4 traducido, así que no existe un camino sin traducción), y los ALG `rtsp`, `sip`, `pptp` y `esp`, también para siempre, cada uno por su nombre: no existe una traducción de ellos entre IPv6 e IPv4 que hacer.

**IPv4 para el suscriptor solo IPv6 (464XLAT).** El programa del suscriptor que solo habla IPv4 pasa por el pool NAT64 a través de un CLAT de su lado, y el CLAT aprende el `nat64-prefix` por los anuncios de router de la interfaz de los suscriptores: `ipv6 nd nat64 <prefijo>` en esa interfaz (vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)). El `commit check` rechaza anunciar un prefijo que ningún pool NAT64 traduce.

**Rutas.** Un pool NAT64 le debe al enrutamiento dos prefijos: el `prefix-outside`, como cualquier pool, y el `nat64-prefix`, del lado IPv6: es hacia él que los suscriptores envían el tráfico destinado a IPv4. Con BGP configurado, el `commit check` advierte cuando nada anuncia el `nat64-prefix` en la familia IPv6, y la advertencia trae las dos líneas que lo resuelven: `<prefijo> next-hop blackhole` en `router static` y `network <prefijo>` en la familia IPv6 del BGP. Un pool en una VRF recibe la forma de la VRF: `ipv6 route <prefijo> blackhole` en el bloque `vrf <nombre>`, adonde `router static` (la tabla principal) no llega.

**Par de alta disponibilidad.** La comparación de mapeo del par cubre el pool NAT64, y el failover se lleva el lado IPv6: una dirección IPv6 en el `vrrp <vrid>` de la interfaz de los suscriptores (la link-local y la global, vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)) hace que el gateway IPv6 acompañe al maestro. En un par de laboratorio el servicio volvió entre 2,8 y 4,0 segundos en las tres fallas medidas (cable del uplink, dataplane detenido, dataplane muerto), en la misma dirección pública y en el mismo bloque; las conexiones en curso se caen, como en IPv4. El `commit check` solo advierte sobre el pool NAT64 cuando el par no tiene ningún router virtual IPv6.

Quién estaba detrás de un puerto público: `show cgnat translation 203.0.113.3 44100` responde con el prefijo IPv6 del suscriptor, mediante la fórmula. A la inversa: `show cgnat subscriber 2001:db8:1200:ab00::10` da el bloque del suscriptor, y `show cgnat top` lista a los suscriptores por prefijo.

## Tres ajustes no se pueden quitar, y el equipo lo indica

`block-size`, `policy` y `mode` **siempre tienen un valor**. No existe un pool sin tamaño de bloque, sin política y sin modo, así que `no block-size 512` no tendría qué significar: quitar la línea no quitaría el ajuste, solo haría que la configuración dejara de decir lo que está haciendo el pool, mientras el pool lo sigue haciendo. El equipo lo rechaza e indica qué escribir en su lugar:

Escribir `no block-size 512` dentro del pool se rechaza, y el rechazo indica qué hacer en su lugar:

```
error: block-size cannot be removed
    every pool has one, so there is no state without it
    set the value you want instead: block-size <64-32768>
```

`policy` y `mode` responden de la misma forma, cambiando el nombre del campo y lo que hay que escribir en su lugar: `policy interleaved|blocked` y `mode deterministic|bpa`.

Para cambiar cualquiera de los tres, escriba el valor que quiere. Son campos de mapeo: el cambio reconstruye el pool y exige `commit remap`.

## `ports`, `vrf` y `outside-vrf` tienen un estado "no dicho"

Estos tres aceptan `no`, y el estado al que vuelven no es un valor: es la **ausencia** de valor, que significa otra cosa:

| Comando | Adónde vuelve |
|---------|---------------|
| `no ports` | al rango de puertos del propio equipo |
| `no vrf` | atiende **todas** las VRF, que no es la misma respuesta que `vrf 0` |
| `no outside-vrf` | deja el tráfico traducido donde ya estaba |

Los tres también son campos de mapeo: quitarlos reconstruye el pool.

## Quitar algo que no está se rechaza

`no prefix-inside 10.0.0.0/8` en un pool que no tiene ese prefijo se rechaza, con el prefijo escrito de vuelta. El pool sigue con el prefijo que usted quería, y casi siempre lo que pasó fue un error de tipeo:

```
error: the pool has no prefix-inside 10.0.0.0/8
```

En cambio `no timeout udp` en un pool que no sobrescribe el timeout de UDP se acepta en silencio: el estado posterior es exactamente el estado pedido; este pool no sobrescribe nada.

# Ejemplo completo

```
configure
 nat
  cgnat
   pool residencial
    prefix-inside 100.64.0.0/10
    prefix-outside 203.0.113.0/24
    block-size 512
    ports 1024 65535
    policy interleaved
    mode deterministic
    timeout udp 300
    timeout tcp-established 7440
    max-sessions 2000
    max-session-rate 200
    utilisation-alarm 85
    tcp-mss auto
    alg ftp on
    alg pptp on
    bypass destination 198.51.100.0/24
    exit
   exit
  exit
 interface enp1s0
  cgnat inside
  exit
 interface enp2s0
  cgnat outside
  exit
 show configuration compare
 commit check
 commit comment "pool residencial inicial"
 exit
save
```

Los campos dentro del pool son los mismos de siempre. Lo que cambió fue el camino hasta él: la forma de una sola línea (`nat cgnat pool residencial`, o la más antigua `cgnat pool residencial`) **ya no se acepta**, ni escrita ni en un archivo guardado. Después de actualizar un equipo, ejecute `save` antes de reiniciar: reescribe el archivo ya en el bloque `nat` > `cgnat`, y el arranque siguiente lee el archivo completo.

# Ver también

* [Configuración de pool](/s/wiki/doc/configuracion-de-pool-Y3cACG9QHA) — la página que reúne este tema
