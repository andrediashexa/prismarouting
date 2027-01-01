# Pool: bypass, reenvío de puertos, filtro, MSS y ALGs

Esta página reúne los ajustes que cambian cómo pasa el tráfico por el pool: lo que no se traduce, los puertos abiertos hacia adentro, quién puede alcanzar a un suscriptor, el tamaño de los segmentos TCP y los protocolos que necesitan ayuda (ALGs). Todos se aplican **en caliente**: cambiarlos no corta a nadie.

# Ejemplo

```
prisma# [edit nat / cgnat / pool residencial] bypass destination 198.51.100.0/24
prisma# [edit nat / cgnat / pool residencial] tcp-mss auto
prisma# [edit nat / cgnat / pool residencial] alg ftp on
```


1. El tráfico hacia `198.51.100.0/24` sale sin traducción.
2. El MSS de los handshakes TCP se ajusta solo a partir de las MTU.
3. El ALG de FTP queda activado (ya viene activado; la línea solo lo deja escrito).

# Bypass — lo que no se traduce

| Comando | Argumento | Efecto |
|---------|-----------|--------|
| `bypass source <prefijo>` | `<A.B.C.D/M>` | origen que necesita mantener su propia dirección |
| `bypass destination <prefijo>` | `<A.B.C.D/M>` | destino que necesita ver el origen real |

El tráfico en bypass sale **sin traducción y sin asignar nada**.

# Reenvío de puertos

```
forward tcp <puerto-público> to <ip-privada> <puerto-privado>
forward udp <puerto-público> to <ip-privada> <puerto-privado>
```

Fija un puerto de entrada en un suscriptor: quien está en internet alcanza ese host por el puerto público. **La dirección pública es la del propio suscriptor** — no una IP suelta del pool.

# Comportamiento NAT: quién alcanza un mapeo abierto

| Comando | Efecto |
|---------|--------|
| `filter endpoint-independent` | cualquiera alcanza un mapeo abierto (*full cone*) — **valor por defecto** |
| `filter address-dependent` | solo el remoto que el suscriptor contactó (*restricted cone*) |

Corresponde al REQ-8 de la RFC 4787.

# MSS clamping

El **MSS** es el tamaño máximo de datos en un segmento TCP. **MSS clamping** es cuando el equipo rebaja ese valor al inicio de la conexión para que los segmentos quepan en el camino.

```
tcp-mss <536-9000>
tcp-mss auto
```

| Comando | Efecto |
|---------|--------|
| `tcp-mss <536-9000>` | rebaja el MSS de los handshakes a ese valor |
| `tcp-mss auto` | deriva el valor de las MTU de las interfaces con `cgnat inside` o `cgnat outside`: la menor de ellas menos 40 (con las interfaces en el valor por defecto del equipo, 1500, da 1460) |
| `no tcp-mss` | lo desactiva |

* Con `auto`, mientras ninguna interfaz esté en el CGNAT, no tiene de dónde derivar y no rebaja nada.
* Por debajo de 536 (el MSS que acepta todo host IPv4) el valor no sirve para nada, y por encima de 9000 no describe ningún camino: los dos se rechazan.

El modo de falla que esto corrige: sin clamp, el otro extremo descarta el segmento y la conexión se cuelga — en silencio, con un contador que afirma que todo se aplicó.

# ALGs

Un **ALG** (*Application Layer Gateway*) ayuda a los protocolos que llevan una dirección dentro del contenido del paquete — o, en el caso del `esp`, que no tienen ningún puerto para que lo use el CGNAT. Sin el ALG, anuncian la dirección privada al otro lado y la conexión de datos nunca se establece.

```
alg ftp  <on|off>
alg rtsp <on|off>
alg pptp <on|off>
alg esp  <on|off>
alg sip  <on|off>
```

| ALG | Qué reescribe |
|-----|---------------|
| `ftp` | PORT/EPRT y las respuestas 227/229 |
| `rtsp` | el `client_port` del encabezado Transport |
| `pptp` | el canal de control y el canal de datos GRE |
| `esp` | nada del payload: ata el túnel IPsec al gateway remoto |
| `sip` | `Via`, `Contact` y el SDP del SIP sobre UDP, y abre el par RTP/RTCP |

Los cinco vienen **activados**. `alg <nombre> off` es la excepción escrita en el pool. `no alg <nombre>` devuelve el ALG al valor por defecto del equipo, en lugar de fijarlo en un valor.

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la visión general
* [Pool NAT64: suscriptores solo IPv6](/s/wiki-es/doc/pool-nat64-suscriptores-solo-ipv6-r5b3kEqjN4) — qué cambia en un pool NAT64
