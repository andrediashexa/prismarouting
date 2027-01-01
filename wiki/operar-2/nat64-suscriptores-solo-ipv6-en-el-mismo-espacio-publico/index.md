# NAT64 — suscriptores solo IPv6 en el mismo espacio público

Esta página explica qué es un pool NAT64 y cuándo usarlo. Sirve para que los suscriptores que reciben solo IPv6 (FTTH o acceso móvil con prefijo delegado) lleguen a la internet IPv4 por el mismo espacio público, dividido en bloques de puertos, que ya usa el CGNAT. Es para quien opera el equipo y responde por los registros.


:::info
**En pocas palabras:** un pool NAT64 es el CGNAT con el lado de adentro en IPv6. El lado de afuera es el mismo IPv4 público, repartido en bloques de puertos. Usa la misma tabla de sesiones, los mismos bloques, el mismo logging y el mismo registro de configuración. El suscriptor se identifica por el **prefijo** que recibe, nunca por una dirección única.

:::

# Cuándo usarlo

**NAT64** es la traducción de IPv6 a IPv4: el suscriptor habla IPv6 y el equipo sale a internet con una dirección IPv4. La pregunta que el registro debe responder es la misma que en el CGNAT: quién tenía esa dirección pública y ese puerto en ese instante.

| Situación | Qué usar |
|-----------|----------|
| Suscriptor con IPv4 privado (100.64.0.0/10), con o sin IPv6 | pool en `nat` > `cgnat` |
| Suscriptor **solo IPv6**, con prefijo delegado, que necesita alcanzar destinos IPv4 | pool en `nat` > `nat64` |
| Aplicación IPv4 dentro de un suscriptor solo IPv6 (juego, VPN, dirección literal) | el mismo pool NAT64, con un CLAT del lado del suscriptor (464XLAT) |

El **CLAT** es un pequeño traductor en el router o en el celular del suscriptor: toma el IPv4 de una aplicación antigua y lo envuelve en IPv6 hasta el equipo. La combinación CLAT + NAT64 se llama **464XLAT**.

DS-Lite, MAP-E/MAP-T y NPTv6 no forman parte del producto.

# El suscriptor es el prefijo, nunca el /128

Dentro de un /64, la dirección de un dispositivo cambia sola (son las extensiones de privacidad de IPv6). Un mapeo determinístico atado a esa dirección no podría existir.

El **prefijo delegado** es estable. Es el que el RADIUS asigna a una persona (atributo Delegated-IPv6-Prefix). El pool corta los prefijos internos en la longitud `subscriber-length`, y cada pedazo es un suscriptor, con su bloque de puertos.

# Cómo pasa el tráfico

Observe en el diagrama las dos formas en que el suscriptor llega al equipo: por el DNS64 (para nombres) y por el CLAT (para aplicaciones IPv4).

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red"]
        S["Suscriptor solo IPv6<br/><small>2001:db8:1200:ab00::/56</small>"]
        C["CLAT en el suscriptor<br/><small>para apps IPv4</small>"]
    end
    D[("Resolvedor DNS64<br/>del proveedor")]
    P(["<b>Prisma</b><br/><small>pool NAT64</small>"])
    subgraph inet["Internet IPv4"]
        I["Sitio IPv4"]
    end
    S -- "pide la dirección<br/>de un nombre" --> D
    D -- "responde una dirección<br/>en el prefijo NAT64" --> S
    S -- "envía al<br/>prefijo NAT64" --> P
    C -- "envuelve el IPv4<br/>en el prefijo NAT64" --> P
    P -- "sale con dirección pública<br/>y puerto del bloque del suscriptor" --> I
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class D ext
```

# Guía de páginas

| Página | Qué responde |
|--------|--------------|
| [NAT64: crear el pool](/s/wiki-es/doc/nat64-crear-el-pool-pcozWmwKLH) | Qué definir antes, la interfaz, el pool, las rutas y el `commit` |
| [NAT64: PREF64 y DNS64 para los suscriptores](/s/wiki-es/doc/nat64-pref64-y-dns64-para-los-suscriptores-Zx4L9n94ym) | Cómo el CLAT y el resolvedor del suscriptor descubren el prefijo NAT64 |
| [NAT64: los campos del pool](/s/wiki-es/doc/nat64-los-campos-del-pool-cjAskjIi92) | Cada campo de `nat` > `nat64` y qué cambia al modificarlo |
| [NAT64: registros y consultas](/s/wiki-es/doc/nat64-registros-y-consultas-xKvwLrBcnq) | Cómo aparece el suscriptor en IPFIX y en syslog, y los comandos `show nat64` |
| [NAT64 en un par activo/standby](/s/wiki-es/doc/nat64-en-un-par-activostandby-uS6q01TZSG) | El gateway IPv6 que sigue al maestro, y lo que se midió en una conmutación |
| [NAT64: límites](/s/wiki-es/doc/nat64-limites-ZLbYbL1A4q) | Qué rechaza el pool NAT64 y por qué |

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA)
* [Logging IPFIX y registro de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy)
