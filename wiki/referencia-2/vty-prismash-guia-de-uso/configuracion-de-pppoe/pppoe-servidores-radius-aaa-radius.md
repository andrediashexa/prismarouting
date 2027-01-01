# PPPoE: servidores RADIUS (aaa > radius)

Esta página explica el bloque `aaa` > `radius`: qué servidores autentican a los suscriptores, en qué orden se usan, adónde va la contabilización y cómo se guardan los secretos.


:::info
**En pocas palabras:** registre hasta 8 servidores con `server`. En el modo `failover` (el predeterminado) siempre va al de menor `priority`; un servidor que no responde queda fuera por un tiempo, y solo **un** suscriptor nota la espera. Cambiar este bloque no tira sesiones, salvo el primer servidor y el `dynamic-authorization`.

:::

# Un ejemplo comentado

```
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] server 192.0.2.20 secret <segredo> role acct priority 3
prisma# [edit aaa / radius] dynamic-authorization listen 10.0.0.1
prisma# [edit aaa / radius] dynamic-authorization client 192.0.2.10 secret <segredo>
```


1. `192.0.2.10` se intenta primero; `192.0.2.11` entra si aquel no responde. Los dos autentican y reciben contabilización.
2. `192.0.2.20` con `role acct` solo recibe contabilización.
3. `dynamic-authorization listen 10.0.0.1`: el equipo empieza a recibir Disconnect y CoA en esa dirección, en el puerto 3799.
4. `dynamic-authorization client 192.0.2.10 ...`: solo ese servidor, con ese secreto, puede enviarlos.

# Las declaraciones

## Servidores

| Declaración | Qué hace |
|-------------|----------|
| `server <endereço> secret <segredo> [auth-port <n>] [acct-port <n>] [role auth\|acct\|both] [priority <1-255>]` | Un servidor. Hasta 8. Detalles justo abajo. |
| `mode failover` o `mode round-robin` | Cómo se usan los servidores. `failover`, si se omite. |
| `nas-identifier <nome>` | El NAS-Identifier enviado (el nombre con el que el equipo se presenta al RADIUS). `prisma-routing`, si se omite. |

Las opciones del `server`:

* **Puertos:** 1812 (autenticación) y 1813 (contabilización), si se omiten.
* `role auth` solo autentica; `role acct` solo recibe contabilización; `both` (el predeterminado) hace las dos cosas.
* `priority`: el menor se intenta primero. Sin ella, el servidor va después del último.

## Tiempos

| Declaración | Qué hace |
|-------------|----------|
| `timeout <1-60>` | Segundos que una solicitud espera respuesta. 3, si se omite. |
| `retries <0-10>` | Reenvíos al mismo servidor antes de pasar al siguiente. 1, si se omite. |
| `dead-time <1-3600>` | Segundos que un servidor que no respondió queda fuera. 30, si se omite. |
| `interim-interval <segundos>` | Actualizaciones intermedias de contabilización: 0 (ninguna) o de 60 a 86400. 300, si se omite. |

## Disconnect, CoA y planes por nombre

| Declaración | Qué hace |
|-------------|----------|
| `dynamic-authorization listen <endereço> [port <n>]` | Dónde recibe el equipo Disconnect y CoA (RFC 5176). Puerto 3799, si se omite. |
| `dynamic-authorization client <endereço> secret <segredo>` | Un servidor que puede enviar Disconnect y CoA, con su secreto. Hasta 16. |
| `rate-profile <nome> down <taxa> up <taxa>` | Las tasas que significa un `sub-qos-policy` del `Cisco-AVPair` con ese nombre. Hasta 64. |

**CoA** (Change of Authorization) es la solicitud que envía el RADIUS para cambiar una sesión activa; **Disconnect** es la que la tira. El uso de los dos y del `rate-profile` está en [PPPoE: Disconnect y CoA](/s/wiki-es/doc/pppoe-disconnect-y-coa-yEnhG4jpxC) y en [PPPoE: límite de banda por el RADIUS](/s/wiki-es/doc/pppoe-limite-de-banda-por-el-radius-d7CmnXyPZs).

# Cómo se eligen los servidores

## `failover` (el predeterminado)

Vea en el diagrama qué pasa cuando el primer servidor cae: solo el primer suscriptor espera.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant P as Prisma
    participant R1 as RADIUS priority 1
    participant R2 as RADIUS priority 2
    P->>R1: Solicitud del suscriptor X
    Note over P,R1: sin respuesta en timeout segundos,<br/>reenviada retries veces
    P->>R2: La misma solicitud va al siguiente
    R2-->>P: Respuesta: X se conecta
    Note over P,R1: R1 queda fuera durante dead-time segundos
    P->>R2: Solicitud del suscriptor Y, directo al siguiente
    R2-->>P: Respuesta: Y se conecta sin esperar
    Note over P,R1: pasado el dead-time, R1 vuelve a ser el primero
```

* Toda solicitud va al servidor de menor `priority`.
* Si no responde en `timeout` segundos, `retries` veces, la solicitud va al siguiente. El que no respondió queda fuera durante `dead-time` segundos: el próximo suscriptor ya va directo al siguiente.
* Con los valores predeterminados, un servidor caído le cuesta 6 segundos a **un** suscriptor y ninguno a los demás.
* Pasado el `dead-time`, vuelve a ser el primero.
* Dos servidores con la misma `priority` reparten la carga entre sí.

## `round-robin`

Cada solicitud va al siguiente servidor activo, en rotación. Los Accounting-Start también se turnan; los Interim y el Stop de una sesión van siempre al servidor que recibió su Start.

## La contabilización

* Sigue la misma elección, entre los servidores que reciben contabilización.
* Los Interim y el Stop de una sesión van al servidor que recibió su Start, mientras este responda.
* Sin ningún servidor de contabilización (todos `role auth`), la contabilización queda desactivada, y el `show pppoe summary` lo indica.
* **Una sesión nunca se tira porque la contabilización se quedó sin respuesta.**

# Los secretos

El secreto de cada servidor y de cada `client` queda en la configuración guardada, para que un `rollback` pueda restaurarlo. **Nunca aparece en pantalla**:

* `show running-config`, `show configuration` y `show configuration compare` muestran `<set, not shown>`;
* en un `compare`, cambiar el secreto aparece como una línea eliminada y una agregada, ninguna de las dos con el valor;
* la contraseña de un `local-user` se trata de la misma manera.

Un secreto con espacio, coma, comillas o `#` se rechaza ya al escribirlo: rompería la configuración generada.

# Cómo saber si salió bien

```
prisma> show pppoe summary
```

Cada servidor aparece en la lista. Uno que el plano de control dio por caído aparece con `failed`. Las caídas y los regresos también quedan en `show log kind radius` (vea [PPPoE: el registro del plano de control](/s/wiki-es/doc/pppoe-el-registro-del-plano-de-control-VrNGhnjpjx)).

# Ver también

* [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) — la visión general
* [PPPoE: qué rechaza el commit](/s/wiki-es/doc/pppoe-que-rechaza-el-commit-Q2jHZ7HHvm) — los rechazos del `aaa` > `radius` también están ahí
