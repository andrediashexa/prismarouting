# NAT64: los campos del pool

Esta página es la referencia de los campos de un pool en `nat` > `nat64`: qué hace cada uno y cuáles tiran sesiones cuando cambian.

# Qué va en `nat64` y qué va en `cgnat`

`nat64` guarda pools y nada más. Las interfaces, el logging, los timeouts y la memoria siguen en `cgnat`, compartidos por los dos tipos de pool.

Un nombre de pool es un solo pool en los dos niveles: no existe un `v6` en `cgnat` y otro `v6` en `nat64`.

# Los campos

| Campo | Qué hace por usted |
|-------|--------------------|
| `prefix-inside <prefijo IPv6>` | los prefijos de los suscriptores; se puede repetir. IPv6 es lo que convierte el pool en NAT64, y un lado de adentro es de una sola familia |
| `subscriber-length <32-128>` | la longitud del prefijo de un suscriptor. Obligatorio en un pool NAT64; ningún `prefix-inside` puede ser más largo que él |
| `nat64-prefix <prefijo IPv6>` | dónde están los destinos IPv4 (RFC 6052); `no nat64-prefix` vuelve a `64:ff9b::/96` |
| `prefix-outside <prefijo IPv4>` | el espacio público, como en un pool IPv4; nunca IPv6 |
| `block-size`, `ports`, `policy` | el bloque de cada suscriptor, con la misma fórmula que un pool IPv4 |
| `mode deterministic` o `mode bpa` | bloque por fórmula o bajo demanda. En `mode bpa` valen `max-blocks`, `initial-allocation` y `block-stride`, como en un pool IPv4 |
| `reserve` | bloques extra para quien llena el suyo, en un pool determinístico; se registran por el prefijo |
| `forward <proto> <puerto> to <host IPv6> <puerto>` | fija un puerto público del bloque del suscriptor a un host de su prefijo. Vea [Reenvío de puertos](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) |
| `tcp-mss` | ajuste del MSS en los dos sentidos; `auto` queda 20 por debajo del IPv4, el tamaño extra del encabezado IPv6 |
| `vrf`, `outside-vrf` | la tabla IPv6 de los suscriptores y la tabla IPv4 por donde sale el tráfico traducido. Dos clientes pueden tener el mismo prefijo interno y el mismo prefijo NAT64 en VRF distintas |
| `max-sessions`, `max-session-rate`, `utilisation-alarm` | los mismos límites y la misma alarma que un pool IPv4 |
| `alg ftp on` | FTP64 (RFC 6384): traduce EPSV/EPRT del cliente IPv6 a PASV/PORT del servidor IPv4. **Apagado a menos que usted lo pida**, al contrario de los ALG IPv4 |

El **MSS** es el tamaño máximo de datos que TCP pone en un paquete. Una **VRF** es una tabla de rutas separada dentro del mismo equipo.


:::warning
**Cambiar el mapeo reconstruye el pool y tira sus sesiones.** Esto vale para prefijos, `subscriber-length`, `nat64-prefix`, `block-size`, `ports`, `policy`, `mode`, `reserve` o VRF, como en un pool IPv4. Vea [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA).

:::

# Ver también

* [NAT64: límites](/s/wiki-es/doc/nat64-limites-ZLbYbL1A4q)
* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS)
