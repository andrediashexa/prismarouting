# Configuración de PPPoE

Esta página es la puerta de entrada a la referencia de PPPoE en el `prismash`. Es para quien va a usar el equipo como **BNG**: el concentrador donde los routers de los suscriptores (los CPE) marcan PPPoE, se autentican en su RADIUS y salen a internet.


:::info
**En pocas palabras:** el bloque `pppoe` indica dónde atiende el equipo y qué direcciones entrega; el bloque `aaa` > `radius` indica quién autentica. El equipo termina cada sesión, limita su ancho de banda y traduce el tráfico por el CGNAT, como lo hace con un suscriptor detrás de una interfaz `inside`.

:::

¿Es la primera vez? Siga [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB), que va en orden, del puerto de acceso al primer suscriptor. Esta página y sus hijas son la **referencia**: qué hace cada declaración, qué rechaza el equipo y cómo leer las sesiones.

# Los términos de esta página

* **PPPoE** es la forma en que el CPE "marca" al proveedor sobre la red Ethernet: pide una sesión, se identifica con usuario y contraseña y recibe una dirección.
* **RADIUS** es el servidor que verifica usuario y contraseña e indica el plan de cada suscriptor. También recibe la **contabilización** (accounting): el aviso de que la sesión empezó, cuántos bytes pasaron y cuándo terminó.
* **Plano de control PPPoE** es el programa del equipo que conversa con los CPE y con el RADIUS. El reenvío de los paquetes queda en el **dataplane**, la parte del equipo que mueve el tráfico.

# Cómo se establece una sesión

Observe en el diagrama quién habla con quién: el CPE solo conversa con Prisma, y Prisma es quien le pregunta al RADIUS.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as Suscriptor (CPE)
    participant P as Prisma
    participant R as RADIUS
    A->>P: Busco un concentrador (PADI)
    P-->>A: Aquí estoy, soy prisma-routing (PADO)
    A->>P: Mi usuario y contraseña (PAP, CHAP o MS-CHAPv2)
    P->>R: ¿Este usuario es válido? (Access-Request)
    R-->>P: Es válido: esta dirección y este plan (Access-Accept)
    P-->>A: Conectado: su dirección, gateway y DNS
    P->>R: La sesión empezó (Accounting-Start)
    loop cada interim-interval
        P->>R: Bytes de la sesión hasta ahora (Interim)
    end
    Note over P: el tráfico IPv4 de la sesión sale por el CGNAT
    P->>R: La sesión cayó (Accounting-Stop)
```

# Un ejemplo completo

Dos servidores RADIUS (el de `priority 1` se intenta primero) y un puerto de acceso que entrega direcciones de `100.64.0.0/10`:

```
prisma> configure
prisma# [edit] aaa
prisma# [edit aaa] radius
prisma# [edit aaa / radius] server 192.0.2.10 secret <segredo> priority 1
prisma# [edit aaa / radius] server 192.0.2.11 secret <segredo> priority 2
prisma# [edit aaa / radius] exit
prisma# [edit aaa] exit
prisma# [edit] pppoe
prisma# [edit pppoe] interface enp2s0
prisma# [edit pppoe] gateway 100.64.0.1
prisma# [edit pppoe] address-pool 100.64.0.10-100.64.3.250
prisma# [edit pppoe] dns 8.8.8.8
prisma# [edit pppoe] exit
prisma# [edit] commit
```

Qué hace cada parte:


1. `aaa` > `radius` > `server ...`: registra los servidores que autentican y reciben la contabilización.
2. `interface enp2s0`: el puerto donde marcan los CPE.
3. `gateway 100.64.0.1`: la dirección del equipo en cada sesión.
4. `address-pool ...`: el rango del que sale la dirección de quien no recibe una del RADIUS.
5. `dns 8.8.8.8`: el resolvedor entregado al CPE.
6. `commit`: genera la configuración del plano de control PPPoE a partir de la candidata y la pone en marcha.

Como todo lo demás, el cambio entra en el `rollback`, en el `commit confirmed` y en el trail de auditoría. Los archivos que lee el plano de control los genera el equipo y se reescriben en cada commit: no los edite a mano.


:::warning
**Todo cambio en el bloque** `pppoe` **reinicia el plano de control PPPoE: todas las sesiones caen** y los CPE vuelven a marcar. El reenvío de los demás suscriptores, el enrutamiento y la VTY no se ven afectados.

Un cambio solo en `aaa` > `radius` (un servidor más, otro modo, otro tiempo) **no tira a nadie**: el plano de control relee la configuración del RADIUS con las sesiones activas. Hay dos excepciones, que reinician: el **primer** servidor (el PPPoE pasa de usuarios locales a RADIUS) y el `dynamic-authorization`.

:::

# Dónde está cada tema

| Página | Qué responde |
|--------|--------------|
| [PPPoE: las declaraciones del bloque pppoe](/s/wiki-es/doc/pppoe-las-declaraciones-del-bloque-pppoe-ECtxMf9osv) | Cada declaración del bloque `pppoe`, qué hace y su valor predeterminado |
| [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki-es/doc/pppoe-servidores-radius-aaa-radius-lbjUBAEFFK) | Los servidores, failover y round-robin, la contabilización y los secretos |
| [PPPoE: qué rechaza el commit](/s/wiki-es/doc/pppoe-que-rechaza-el-commit-Q2jHZ7HHvm) | Cada configuración que el equipo no acepta, y por qué |
| [PPPoE: límite de banda, IPv6 y CoA](/s/wiki-es/doc/pppoe-limite-de-banda-ipv6-y-coa-FrZB6QdGWk) | El plan de banda, cola o descarte, IPv6, Disconnect y CoA |
| [PPPoE: sesiones, historial y registro](/s/wiki-es/doc/pppoe-sesiones-historial-y-registro-GbLU5TFIXq) | Ver y tirar sesiones, quién tenía cada dirección y el `show log` |


:::info
**Lo que todavía no existe:** QinQ y alta disponibilidad de las sesiones. Una sesión es siempre IPv4 con IPv6 opcional: solo IPv6 no existe. El shaper tiene una cola por sesión, no una por conexión: un UDP por encima del plan hace esperar el resto del tráfico del propio suscriptor.

:::

# Cómo saber si salió bien

```
prisma> show pppoe summary
prisma> show pppoe sessions
```

* El `show pppoe summary` debe decir `running` y contar las sesiones activas.
* Cada suscriptor que marcó aparece en `show pppoe sessions` con la dirección que recibió.
* En su RADIUS, cada sesión deja un Accounting-Start, las actualizaciones intermedias con los bytes de la sesión y, al caer, un Accounting-Stop.

# Ver también

* [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB) — la primera vez, en orden, del puerto de acceso al primer suscriptor
* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — el pool que traduce las sesiones
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — el `prefix-inside` que cubre las direcciones de las sesiones
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — la subinterfaz con la VLAN de acceso
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo aplicar lo que se configuró aquí
