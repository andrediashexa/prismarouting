# Pool NAT64: suscriptores solo IPv6

Esta página muestra el pool NAT64: el suscriptor que solo tiene IPv6 alcanza servidores IPv4 por el mismo espacio público del CGNAT. Muestra dónde está en la VTY y qué tiene de diferente respecto a un pool IPv4.


:::info
**En pocas palabras:** un pool con `prefix-inside` IPv6 es un pool NAT64 (RFC 6146). Está en `nat` > `nat64`, no en `cgnat`. El suscriptor es el **prefijo delegado**, y cada uno recibe un bloque de puertos como en el CGNAT IPv4.

:::

# Por qué el suscriptor es un prefijo

El suscriptor es el **prefijo delegado**, no una dirección. Un /128 dentro de un /64 cambia con las extensiones de privacidad de IPv6. El prefijo es lo que el RADIUS asigna a una persona.

# Ejemplo completo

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

* Cada /56 de `2001:db8:1200::/40` recibe un bloque de 2048 puertos, con la misma fórmula del modo determinístico.
* El suscriptor habla con `64:ff9b:1:c000:2:200::` y el servidor `192.0.2.2` ve la dirección pública y un puerto del bloque de ese suscriptor.
* Con el prefijo bien conocido `64:ff9b::/96` (el valor por defecto), las direcciones IPv4 no globales — privadas, de documentación, de laboratorio — no son alcanzables, como manda la RFC 6052.

`subscriber-length` y `nat64-prefix` son campos de **mapeo**: cambiar cualquiera reconstruye el pool.


:::warning
**El pool NAT64 está en** `**nat**` **>** `**nat64**`**, no en** `**cgnat**`**.** Escrito dentro de `cgnat`, como en las versiones 0.150.0 a 0.150.11, se rechaza en el `commit check` y al cargar el archivo guardado, con la forma nueva en el mensaje. Reescriba el pool en `nat64` antes de actualizar el equipo.

:::

* En `nat64` solo existen pools. Interfaces, logging, timeouts y memoria siguen en `cgnat`, y valen para los dos tipos de pool.
* Un nombre de pool es un solo pool, en los dos niveles.

# Pantallas y comandos solo de NAT64

| Comando | Qué hace |
|---------|----------|
| `show nat64 pool` | muestra los pools NAT64 |
| `show nat64 subscriber <IPv6>` | muestra un suscriptor NAT64 |
| `show nat64 translation <público> <puerto>` | quién estaba detrás de una dirección pública y puerto |
| `clear nat64 subscriber <IPv6>` | limpia un suscriptor NAT64 |

El `show cgnat` sigue mostrando el equipo entero, NAT44 y NAT64:

* `show cgnat translation 203.0.113.3 44100` responde con el prefijo IPv6 del suscriptor, por la fórmula.
* `show cgnat subscriber 2001:db8:1200:ab00::10` da el bloque del suscriptor.
* `show cgnat top` lista los suscriptores por el prefijo.

# Qué vale igual, y qué cambia

**Determinístico o BPA.** En `mode bpa`, con `max-blocks`, `initial-allocation` y `block-stride`, el pool NAT64 asigna bloques bajo demanda como un pool IPv4. Cada asignación y liberación sale en el log nombrando al suscriptor por el prefijo delegado (vea [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy)).

**Valen igual:** `reserve`, `tcp-mss`, `vrf` y `outside-vrf`, `max-sessions`, `max-session-rate`, `utilisation-alarm`, timeouts y `filter`. Con dos diferencias:

* El `tcp-mss auto` queda 20 bytes por debajo del de un pool IPv4, porque el encabezado IPv6 del lado del suscriptor es 20 bytes mayor.
* El `vrf` de un pool NAT64 es una tabla IPv6: dos clientes pueden tener el mismo prefijo interno en VRF diferentes, cada uno con su pool.

**Reenvío de puertos hacia un host IPv6.** El `forward` apunta a un host del prefijo del suscriptor, y quien está en la internet IPv4 alcanza ese host por el puerto público:

```
forward tcp 12000 to 2001:db8:1200:ab00::10 8080
```

El puerto público tiene que estar en el bloque del propio suscriptor, como en un pool IPv4. Un segundo host del mismo prefijo con el mismo puerto privado se rechaza.

**ALG:** solo el `ftp`, que traduce el `EPSV` y el `EPRT` de un cliente IPv6 al `PASV` y el `PORT` de un servidor IPv4 (RFC 6384). En un pool NAT64 viene **desactivado** hasta que usted escriba `alg ftp on` (vea [Protocolos y ALGs](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu)).

**Rechazados siempre en un pool NAT64:**

* `bypass` — un paquete IPv6 hacia el prefijo NAT64 solo llega al IPv4 traducido, así que no existe camino sin traducción;
* los ALGs `rtsp`, `sip`, `pptp` y `esp`, cada uno por su nombre — no existe traducción de ellos entre IPv6 e IPv4 que hacer;
* prefix-list en los lados del pool.

# IPv4 para el suscriptor solo IPv6 (464XLAT)

El programa del suscriptor que solo habla IPv4 pasa por el pool NAT64 a través de un **CLAT** de su lado (un traductor en el router del cliente). El CLAT aprende el `nat64-prefix` por los anuncios de router de la interfaz de los suscriptores: `ipv6 nd nat64 <prefijo>` en esa interfaz (vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)). El `commit check` rechaza anunciar un prefijo que ningún pool NAT64 traduce.

# Rutas

Un pool NAT64 necesita dos prefijos en el enrutamiento:

* el `prefix-outside`, como cualquier pool;
* el `nat64-prefix`, del lado IPv6 — es hacia él que los suscriptores envían el tráfico para el IPv4.

Con BGP configurado, el `commit check` avisa cuando nada anuncia el `nat64-prefix` en la familia IPv6. El aviso trae las dos líneas que lo resuelven: `<prefijo> next-hop blackhole` en `router static` y `network <prefijo>` en la familia IPv6 del BGP. Un pool en una VRF recibe la forma de la VRF: `ipv6 route <prefijo> blackhole` en el bloque `vrf <nombre>`, adonde el `router static` (la tabla principal) no llega.

# Par de alta disponibilidad

La comparación de mapeo del par cubre el pool NAT64, y el failover lleva el lado IPv6. Una dirección IPv6 en el `vrrp <vrid>` de la interfaz de los suscriptores (la link-local y la global, vea [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg)) hace que el gateway IPv6 acompañe al maestro.

En un par de laboratorio el servicio volvió entre 2,8 y 4,0 segundos en las tres fallas medidas (cable del uplink, dataplane detenido, dataplane muerto), en la misma dirección pública y en el mismo bloque. Las conexiones en curso se caen, como en IPv4. El `commit check` solo avisa sobre el pool NAT64 cuando el par no tiene ningún router virtual IPv6.

# Ver también

* [NAT64 — suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) — el pool NAT64 puesto en producción: rutas, PREF64, DNS64, registros y el par
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la visión general
