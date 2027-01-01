# Protocolos y ALG

Esta página dice qué protocolos atraviesan este CGNAT solos, cuáles necesitan un ALG y cuáles **no están soportados**. Es para quien está diagnosticando "funciona en la LAN, pero no por internet".


:::info
**En pocas palabras:** cinco ALG vienen listos y **activados** en todo pool IPv4: `ftp`, `rtsp`, `pptp`, `esp` y `sip` (solo SIP sobre UDP). Usted solo los toca para desactivar uno que estorba. Ante la duda, el ALG deja el paquete intacto en vez de reescribirlo mal.

:::

# Por qué algunos protocolos necesitan ayuda

Algunos protocolos llevan dirección o puerto **dentro del payload** (el contenido del paquete). Se rompen detrás de cualquier NAT, a menos que el NAT también reescriba el payload. El canal de control se levanta, anuncia una dirección privada al otro lado, y la conexión de datos nunca se establece.

El **ALG** (*Application-Level Gateway*) es la parte del equipo que entiende esos protocolos y reescribe ese anuncio. Piense en un traductor que corrige la dirección del remitente escrita dentro de la carta, no solo en el sobre.

# Lo que está construido

Son cinco, que se activan y desactivan por pool con `alg <nome> <on|off>`. Todos vienen **activados**: un pool que no dice nada sobre ALG tiene los cinco funcionando.

| ALG | Qué reescribe | Síntoma sin él |
|-----|---------------|----------------|
| `ftp` | `PORT`/`EPRT` y las respuestas 227/229 | FTP funciona en modo pasivo y falla en activo, todavía común en equipos industriales y heredados |
| `rtsp` | el `client_port` del encabezado Transport | cámara IP y algunos streamers: funciona en la LAN, imagen negra desde afuera |
| `pptp` | el canal de control y el canal de datos GRE | la VPN hacia un concentrador corporativo antiguo no conecta de ninguna manera |
| `esp` | nada del payload: solo ata el túnel al gateway remoto | varios suscriptores detrás de una dirección pública no logran IPsec sin NAT-T |
| `sip` | `Via`, `Contact` y el SDP (`c=` y `m=`) de SIP **sobre UDP**, y abre el par RTP/RTCP | el VoIP se registra, pero nadie logra llamar al suscriptor, o la llamada se completa sin audio |

## Desactivar o reactivar un ALG

El comando sirve para el caso contrario: desactivar uno que estorba, o reactivar el que alguien desactivó.


1. Desactívelo (o actívelo, con `on`) en el pool:

   ```
   configure
    nat
     cgnat
      pool residencial
       alg sip off
       exit
      exit
     exit
    commit
   ```
2. Para borrar la elección y volver al predeterminado (activado), use `no alg sip` en el mismo lugar.

Es un ajuste **aplicado sin reconstruir**: no tira sesiones.

## Ver lo que está vigente

Para ver lo que el **dataplane** (la parte del equipo que reenvía los paquetes) está aplicando de verdad, y no lo que dice el archivo, pool por pool, con los cinco y el estado de cada uno:

```
show cgnat alg
```

# Lo que NO está construido

| Protocolo | Síntoma | Situación |
|-----------|---------|-----------|
| **SIP sobre TCP/TLS** | poco común en CPE residencial; TLS es intocable para cualquier NAT | ausente, por decisión |
| **TFTP**  | aprovisionamiento de algunos CPE | ausente, por decisión: no se construirá |
| **GRE puro** (sin PPTP) | túnel GRE simple, sin canal de control | no se traduce: no tiene identificador por flujo, y varios suscriptores detrás de una dirección no serían separables. Se descarta con contador propio |

Deliberadamente **no** se construirán: H.323, MGCP, SCCP, MSRPC, NetBIOS, IRC/DCC, TFTP y DNS.

# La regla que protege el tráfico

Un payload malformado o inesperado **deja el paquete intacto** e incrementa un contador. Nunca se reescribe ante la duda.

El motivo: un ALG que reescribe un payload que interpretó mal es peor que ningún ALG, porque corrompe tráfico que simplemente dejaría de conectar.

Por eso, para verificar un ALG, mire el **paquete capturado**, y no el contador. Un ALG incrementa su contador tanto si la reescritura salió bien como si no.

## Los contadores de los ALG

Los contadores de cada ALG aparecen en `show cgnat drops`, en la parte que lista todo lo demás que contó el CGNAT, solo los que no están en cero: `SIP messages rewritten` junto a `SIP message not understood, left untouched`, y el mismo par para FTP, RTSP y PPTP.

* Un contador de "reescrito" que sube dice que el ALG está viendo el protocolo.
* Uno de "no entendido" que sube dice que existe un equipo cuyo formato el ALG se niega a tocar.

# Diagnóstico: la aplicación no funciona detrás del CGNAT

| Lo que usted ve | Causa probable | Qué hacer |
|-----------------|----------------|-----------|
| El protocolo lleva dirección en el payload: FTP, RTSP, PPTP, SIP/UDP, ESP | ALG desactivado o formato que el ALG rechaza | revise el ALG en el pool con `show cgnat alg` y los contadores en `show cgnat drops` |
| El protocolo es SIP/TCP, TFTP o GRE puro | no hay ALG para él en este producto | vea la tabla "Lo que NO está construido" arriba |
| Conecta y se traba a mitad de camino | MSS / PMTUD    | use `tcp-mss auto` en el pool; dentro de un túnel, vea [PPTP, IPsec y el túnel que se traba](/s/wiki-es/doc/pptp-ipsec-y-el-tunel-que-se-traba-en-el-primer-archivo-7g7eEcr9hM) |
| Ninguno de los casos anteriores | filtrado o sesión | `show cgnat drops` y [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) |

# Las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [PPTP, IPsec y el túnel que se traba en el primer archivo](/s/wiki-es/doc/pptp-ipsec-y-el-tunel-que-se-traba-en-el-primer-archivo-7g7eEcr9hM) | Límites de PPTP y de IPsec, y el PMTUD dentro de túneles |
| [El ALG de SIP en detalle](/s/wiki-es/doc/el-alg-de-sip-en-detalle-RNPZKgznWc) | Qué reescribe el ALG de SIP, qué no toca y por qué no trata SIP sobre TCP |
| [FTP en un pool NAT64](/s/wiki-es/doc/ftp-en-un-pool-nat64-UabhTduBfp) | El ALG de la RFC 6384, desactivado de forma predeterminada |

# Ver también

* [Comportamiento NAT y compatibilidad](/s/wiki-es/doc/comportamiento-nat-y-compatibilidad-QvEXCgxsQE) — cuando el problema es el filtrado, no el payload
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — los campos `alg` y `tcp-mss`
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — cómo activar un ALG paso a paso
