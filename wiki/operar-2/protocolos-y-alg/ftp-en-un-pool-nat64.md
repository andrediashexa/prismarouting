# FTP en un pool NAT64

Esta página explica el único ALG de un pool NAT64, el de FTP, que viene desactivado y que usted activa solo donde lo necesita.


:::info
**En pocas palabras:** en un pool NAT64 (suscriptor solo con IPv6, servidor solo con IPv4), el login FTP funciona pero todo listado se traba. El `alg ftp` del pool NAT64 traduce los comandos entre las dos mitades. Los otros cuatro ALG se rechazan en un pool NAT64.

:::

# El problema

En un [pool NAT64](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) el suscriptor solo tiene IPv6 y el servidor solo tiene IPv4. El cliente IPv6 habla `EPSV` y `EPRT` (no tiene otra cosa que hablar), y muchos servidores IPv4 antiguos solo entienden `PASV` y `PORT`. El login funciona y todo listado se traba.

# Lo que traduce el ALG

El `alg ftp` de un pool NAT64 es el ALG de la RFC 6384, que traduce entre las dos mitades:

| El cliente envía | El servidor recibe | El cliente recibe de vuelta |
|------------------|--------------------|-----------------------------|
| `EPSV`           | `PASV`             | la respuesta `227` del servidor reescrita como `229`, solo con el puerto |
| `EPRT` con su propia dirección IPv6 | `PORT` con la dirección pública y un puerto del bloque del suscriptor | la respuesta del servidor   |
| `EPSV ALL`, o `EPSV` con otro protocolo | un `NOOP`, en su lugar | `504` o `522`, respondidos por el equipo |
| `ALGS STATUS64`, `ENABLE64`, `DISABLE64` | un `NOOP`, en su lugar | `216`, con el estado de la traducción |

Después de un `AUTH` que el servidor acepta, el equipo no traduce nada más en esa conexión: el canal de control pasó a ser TLS.

# Activar el ALG

El ALG **viene desactivado**, al contrario de los ALG de un pool IPv4. La propia RFC 6384 recomienda activarlo solo donde se necesita, porque con él el `EPSV` hacia un servidor que entendería `EPSV` se convierte en `PASV` sin necesidad.

Actívelo en el pool NAT64 que atiende a suscriptores con este problema. Un pool NAT64 está en `nat` > `nat64`, junto a `cgnat`, y no dentro de él:

```
configure
 nat
  nat64
   pool v6
    alg ftp on
    exit
   exit
  exit
 commit
```

# Los otros cuatro se rechazan

**Los otros cuatro ALG se rechazan en un pool NAT64**, para siempre, cada uno por su nombre en el `commit check`:

* **RTSP y SIP** llevan direcciones en el SDP, y ninguna RFC traduce eso entre IPv6 e IPv4. Para SIP, la RFC 6157 usa ICE y relay, no un traductor que reescribe el cuerpo.
* **El GRE de PPTP y el ESP** no son protocolos que lleve el NAT64 con estado.

IPsec atraviesa NAT64 como NAT-T, en UDP 4500, sin ningún ALG.

# Cómo saber si salió bien

El suscriptor IPv6 logra listar directorios en el servidor FTP IPv4 antiguo, y no solo hacer login.

# Ver también

* [Protocolos y ALG](/s/wiki-es/doc/protocolos-y-alg-EQ2SXh1xAu) — la visión general
* [NAT64: suscriptores solo IPv6 en el mismo espacio público](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS)
