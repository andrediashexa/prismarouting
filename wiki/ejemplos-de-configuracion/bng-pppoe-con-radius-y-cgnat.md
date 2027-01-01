# BNG PPPoE con RADIUS y CGNAT

Este ejemplo pone Prisma Routing en el lugar del concentrador PPPoE. El suscriptor marca en la VLAN 100, se autentica en su RADIUS, recibe el plan de ancho de banda y sale a internet traducido por el CGNAT.


:::info
**En pocas palabras:** el equipo se convierte en **BNG** (el equipo que termina las conexiones de los suscriptores). Le pregunta al RADIUS si cada usuario es válido, entrega una dirección interna y aplica el plan; el CGNAT traduce esa dirección a la salida.

:::

# El escenario

* **PPPoE** es el "marcado" del CPE: abre una sesión con usuario y contraseña.
* **RADIUS** es el servidor que guarda usuarios, contraseñas y planes; también recibe el **Accounting** (el registro de inicio y fin de cada sesión).

Observe que el puerto de acceso no tiene dirección IP: cada sesión PPPoE se vuelve una interfaz propia y entra al CGNAT por su cuenta.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph rede["Su red de acceso"]
        C["CPE del suscriptor<br/><small>marca PPPoE en la VLAN 100</small>"]
    end
    P(["<b>Prisma</b><br/><small>BNG + CGNAT<br/>pool 203.0.113.0/28</small>"])
    R[("RADIUS<br/><small>192.0.2.10 y .11</small>")]
    subgraph inet["Internet"]
        U["Upstream<br/><small>198.51.100.1</small>"]
    end
    C -- "sesión PPPoE (enp1s0.100)" --> P
    P -. "Access-Request y Accounting" .-> R
    P -- "tráfico traducido (enp2s0)" --> U
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    classDef ext fill:#FFF6DF,stroke:#E5B84A,color:#3A2A05
    class P prisma
    class R ext
```

Y esta es la conversación de un marcado, desde el pedido hasta la navegación:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
sequenceDiagram
    autonumber
    participant A as CPE del suscriptor
    participant P as Prisma
    participant R as RADIUS
    A->>P: Quiero conectarme (PPPoE)
    P->>R: ¿Este usuario y contraseña son válidos?
    R-->>P: Sí, y use este plan (y tal vez esta dirección)
    P-->>A: Conectado, esta es su dirección interna
    P->>R: Accounting-Start: la sesión comenzó
    A->>P: Navega por internet
    Note over P: El CGNAT traduce con el pool que contiene la dirección de la sesión
```

La sesión se vincula al pool cuyo `prefix-inside` contiene la dirección que recibió.

# La configuración completa

```
interface enp1s0
 description acesso-olt
 no shutdown
 exit
interface enp1s0.100
 vlan 100
 exit
interface enp2s0
 description upstream
 ipv4 address 198.51.100.2/30
 cgnat outside
 no shutdown
 exit
nat
 cgnat
  pool assinantes-pppoe
   prefix-inside 100.64.0.0/22
   prefix-outside 203.0.113.0/28
   block-size 512
   ports 1024 65535
   mode deterministic
   tcp-mss auto
   exit
  exit
 exit
aaa
 radius
  server 192.0.2.10 secret troque-este-segredo priority 1
  server 192.0.2.11 secret troque-este-segredo priority 2
  mode failover
  nas-identifier bng-centro
  exit
 exit
pppoe
 interface enp1s0.100
 gateway 100.64.0.1
 address-pool 100.64.0.10-100.64.3.250
 dns 192.0.2.53
 dns 192.0.2.54
 tcp-mss 1452
 rate-limit default 20M/10M
 exit
! routing
router static
 0.0.0.0/0 next-hop 198.51.100.1 description upstream
 203.0.113.0/28 next-hop blackhole description pool assinantes-pppoe
 exit
```

El pool público todavía necesita llegar a internet: anuncie `203.0.113.0/28` en BGP como en el [ejemplo determinístico](/s/wiki-es/doc/cgnat-deterministico-con-un-upstream-en-bgp-8uslYPA7NE), o pídale al upstream una ruta estática hacia él.

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `interface enp1s0` y `enp1s0.100` | La placa orientada a la OLT y la subinterfaz de la VLAN 100. Sin dirección IP y sin `cgnat inside` |
| `interface enp2s0` | El lado de afuera, hacia el upstream (`cgnat outside`) |
| `nat` > `cgnat` > `pool assinantes-pppoe` | El pool determinístico que traduce las direcciones entregadas a las sesiones |
| `aaa` > `radius` | Los dos servidores RADIUS con el secreto y el orden (`priority`); `mode failover` usa el segundo solo si falla el primero; `nas-identifier` es el nombre con el que se presenta el equipo |
| `pppoe` | Dónde escuchar (`interface enp1s0.100`), el gateway de las sesiones, el rango de direcciones, los DNS, el MSS y el plan predeterminado (`rate-limit default 20M/10M`) |
| `router static` | La salida por el upstream y la ruta `blackhole` del pool, que da algo para anunciar |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp1s0`, `vlan 100` | La placa orientada a la OLT y la etiqueta que envían los CPE | Todas las interfaces de acceso quedan en la **misma** placa; sin etiqueta, use la propia `enp1s0` en `pppoe` |
| `100.64.0.1` y el rango `address-pool` | Una dirección del equipo y el rango para quienes el RADIUS no envía `Framed-IP-Address` | Todo eso tiene que estar dentro de un `prefix-inside`, o el `commit` lo rechaza |
| `192.0.2.10`, `.11` y el secreto | Sus servidores RADIUS y el secreto real | El equipo tiene que estar registrado en el RADIUS como cliente (NAS) con el mismo secreto |
| `20M/10M`     | El plan para quienes el RADIUS no envía plan | El plan de cada uno viene del RADIUS, en `Prisma-Rate-Limit-Down` y `-Up`, en kbit/s |
| `dns`         | Sus resolvedores | Hasta dos |


:::warning
**Todo cambio en el bloque** `**pppoe**` **tumba todas las sesiones**: el plano de control se reinicia y los CPE vuelven a marcar. En producción, modifíquelo en una ventana. Cambiar solo el `aaa` no tumba a nadie, salvo el primer servidor configurado.

:::


:::warning
**Sin un colector de syslog, el historial de sesiones, que dice quién tenía cada dirección interna, queda solo dentro del equipo.** Configure el colector antes de poner suscriptores reales.

:::

# Cómo aplicar


1. Entre en `configure` y pegue el bloque completo. Solo una cuenta `prisma-admin` (o `root`) modifica `pppoe` y `aaa`.
2. Ejecute `commit check`: dice lo que el `commit` rechazaría, antes de aplicar nada. Después ejecute `commit`.
3. Ejecute `save` para grabar en disco.

# Cómo saber si salió bien

```
prisma> show pppoe summary
prisma> show pppoe sessions
prisma> show cgnat subscriber 100.64.0.10
```

* `show pppoe summary` muestra `control plane` `running`, la interfaz de acceso y cada servidor RADIUS, ninguno `failed`.
* `show pppoe sessions` lista una sesión por línea, con usuario, dirección y plan. La que todavía se está autenticando muestra `start`.
* `show cgnat subscriber` con la dirección de la sesión muestra el bloque de puertos después de que el suscriptor navega.


:::success
Un CPE de prueba marca, aparece en `show pppoe sessions` con dirección y plan, navega por la dirección pública del pool, y el RADIUS recibe el Accounting-Start.

:::

# Ver también

* [Poner suscriptores PPPoE en el aire, paso a paso](/s/wiki-es/doc/poner-suscriptores-pppoe-en-el-aire-paso-a-paso-LS7Pm8pSyB) — este escenario en pasos, con IPv6, CoA y el historial de sesiones
* [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) — cada línea del bloque `pppoe`
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — quién tenía la dirección, y cómo probarlo
