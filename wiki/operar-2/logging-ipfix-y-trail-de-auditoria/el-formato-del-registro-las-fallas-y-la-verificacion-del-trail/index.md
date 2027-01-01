# El formato del registro, las fallas y la verificación del trail

Esta página describe el formato de cada registro de conexión exportado y por qué el registro de liberación es obligatorio. Las fallas (parada, caída) y la verificación del trail están en las páginas hijas. Forma parte de [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy).


:::info
**En pocas palabras:** cada registro sigue la RFC 8158 y dice cuándo, qué evento (16 asignado, 17 liberado, 12 puertos agotados), qué suscriptor, qué dirección pública y qué rango de puertos. Sin el registro de liberación, una consulta puede apuntar a un suscriptor inocente.

:::

# El formato del registro (RFC 8158)

Cada registro exportado tiene estos campos. **IE** (*Information Element*) es el número que identifica cada campo en IPFIX.

| IE  | Nombre | Bits | Obligatorio | Contenido |
|----:|--------|-----:|-------------|-----------|
| 323 | `observationTimeMilliseconds` | 64   | sí          | instante del evento, en UTC |
| 230 | `natEvent` | 8    | sí          | 16, 17 o 12 |
| 8   | `sourceIPv4Address` | 32   | sí          | dirección del suscriptor |
| 225 | `postNATSourceIPv4Address` | 32   | sí          | dirección pública asignada |
| 361 | `portRangeStart` | 16   | sí          | inicio del bloque |
| 362 | `portRangeEnd` | 16   | no          | fin del bloque |
| 283 | `natPoolId` | 32   | no          | índice del pool |

Los tres valores de `natEvent` que se usan:

| Valor | Evento |
|------:|--------|
| **16** | bloque asignado (incluye extensión) |
| **17** | bloque liberado |
| **12** | puertos agotados (uno por suscriptor cada 10 segundos) |

También hay una **segunda plantilla** (template), con dos campos, que lleva el marcador de reinicio (explicado en [Cuando el equipo se detiene o se cae](/s/wiki-es/doc/cuando-el-equipo-se-detiene-o-se-cae-XnrtgVkyem)):

| IE  | Nombre | Bits | Contenido |
|----:|--------|-----:|-----------|
| 323 | `observationTimeMilliseconds` | 64   | instante en que se escribió el marcador |
| 160 | `systemInitTimeMilliseconds` | 64   | instante en que empezó esta encarnación del dataplane |


:::warning
**Los registros recolectados por TCP en versiones hasta la 0.34.0 tienen mal el campo de hora.** Llevaban segundos desde el arranque del dataplane en vez de la hora del día: el colector decodificaba una asignación como `00:00:05`. El exportador UDP, que llevaba los mismos eventos, decodificaba la hora correcta.

Tres consecuencias, y la tercera es la que importa para la retención legal:

* los registros de arranques diferentes **no se pueden ordenar**, porque el reloj vuelve a cero en cada reinicio y el log va hacia atrás;
* los dos transportes no podían corroborarse entre sí, que es la única razón para ejecutar los dos;
* **un pedido que nombra una hora del día (que es todo pedido que este log existe para responder) no se podía resolver.**

Corregido en la **0.35.0**. Un log ya recolectado por TCP se puede reparar si se conoce la hora de arranque del equipo; **nada recupera el orden entre reinicios**. Si usted opera en modo BPA y recolectó por TCP en una versión anterior, trátelo como un problema de retención, no cosmético.

:::

## Suscriptor de un pool NAT64

El suscriptor de un [pool NAT64](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) tiene una plantilla propia, porque IPFIX no tiene un campo que sea "una dirección IPv4 o IPv6". Es la misma tabla con la dirección IPv6 en lugar de la IPv4, como manda la sección 4.6.10 de la RFC 8158, más el tamaño del prefijo. La RFC no lista ese campo, pero este equipo lo necesita: el suscriptor es el prefijo delegado, y solo la dirección nombraría un /128 de él.

| IE  | Nombre | Bits | Contenido |
|----:|--------|-----:|-----------|
| 27  | `sourceIPv6Address` | 128  | el prefijo delegado del suscriptor, dirección de red |
| 29  | `sourceIPv6PrefixLength` | 8    | su tamaño, el `subscriber-length` del pool |

* Los demás campos son los mismos y en el mismo orden.
* En el syslog, el suscriptor sale como prefijo: `subscriber="2001:db8:1200:ab00::/56"`.
* Un pool NAT64 determinístico no registra ningún bloque, igual que en IPv4. El trail de configuración guarda el prefijo IPv6 interno, el `subscriber-length` y el `nat64-prefix`, y con ellos la fórmula responde por cualquier instante.

# Por qué la liberación es obligatoria

Este es el punto más fácil de pasar por alto, y cambia la respuesta jurídica. Observe en el diagrama el intervalo entre la liberación y la nueva asignación: en él, nadie tiene el bloque.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant P as Prisma
    participant C as Colector
    P->>C: t0: bloque B asignado al suscriptor X (natEvent 16)
    P->>C: t1: bloque B liberado por inactividad (natEvent 17, obligatorio)
    Note over P,C: t1.5: nadie tiene el bloque B
    P->>C: t2: bloque B asignado al suscriptor Y (natEvent 16)
```

Un juez pregunta quién tenía (IP, puerto en B) en **t1.5**. La consulta natural, *"la última asignación antes de ese instante"*, responde **X**.


:::warning
Es incorrecto: en t1.5 nadie tenía ese bloque. El proveedor entregaría a un suscriptor inocente.

En t0.5 y t2.5 la misma consulta acierta. El error aparece **solo en el hueco**, que es exactamente donde nadie prueba.

:::

Por eso el `natEvent 17` en la liberación es una corrección, no un capricho.

# Lo que se rechaza

**El log por flujo no existe y no va a existir.** Es precisamente lo que el bloque de puertos se hizo para evitar. Un CGNAT que registra cada flujo genera un volumen que ningún proveedor puede guardar durante un año de forma útil.

# Las páginas de este tema

| Página | Qué trae |
|--------|----------|
| [Cuando el equipo se detiene o se cae](/s/wiki-es/doc/cuando-el-equipo-se-detiene-o-se-cae-XnrtgVkyem) | las liberaciones en la parada planificada, el spill, el corte de energía y el marcador de reinicio |
| [Verificar que el trail no fue adulterado](/s/wiki-es/doc/verificar-que-el-trail-no-fue-adulterado-Zps9Gdd5Kx) | `show cgnat history verify` y cómo leer cada resultado |

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la página que reúne este tema
