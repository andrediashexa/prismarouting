# Gestión en una VRF propia

Este ejemplo pone la placa de gestión y sus rutas en una VRF. Así la ruta default de los suscriptores queda sola en la tabla principal, y el equipo sigue respondiendo SSH, API y SNMP por el gateway de gestión.


:::info
**En pocas palabras:** una **VRF** es una tabla de rutas separada, como un segundo enrutador dentro del mismo equipo. La gestión recibe la suya (`mgmt`, tabla 100) con su propia ruta default; los suscriptores se quedan con la tabla principal.

:::

# El escenario

Sin la VRF, la ruta default del instalador (el camino por el que usted llega al equipo) y la default de los suscriptores compiten por la misma tabla, y gana la del instalador. El tráfico de los suscriptores sale por la gestión, o se descarta. Con la VRF, cada una tiene su tabla.

Observe que cada lado tiene su propia ruta default, en tablas diferentes.

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph ger["Gestión · VRF mgmt, tabla 100"]
        NOC["NOC<br/><small>198.51.100.0/24</small>"]
        GW["Gateway de gestión<br/><small>192.0.2.1</small>"]
    end
    P(["<b>Prisma</b><br/><small>enp1s0 192.0.2.10/24 en la VRF<br/>enp3s0 203.0.113.2/24 en la principal</small>"])
    subgraph assin["Suscriptores · tabla principal"]
        ISP["Upstream<br/><small>203.0.113.254</small>"]
    end
    NOC -- "SSH, API, SNMP" --> GW
    GW -- "llega por la enp1s0" --> P
    P -- "default de los suscriptores por la enp3s0" --> ISP
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class P prisma
```

# La configuración completa

```
vrf mgmt table 100
interface enp1s0
 description gerencia
 vrf 100
 exit
interface enp3s0
 description uplink
 ipv4 address 203.0.113.2/24
 cgnat outside
 no shutdown
 exit
! routing
vrf mgmt
 ip route 0.0.0.0/0 192.0.2.1
 ip route 198.51.100.0/24 192.0.2.1
 exit
router static
 0.0.0.0/0 next-hop 203.0.113.254 description upstream
 exit
system
 management
  vrf mgmt
  exit
 exit
```

El ejemplo es el de un equipo con una placa solo de gestión, que es la del instalador. La dirección de gestión (`192.0.2.10/24`) **no** va en el bloque: queda donde la puso el instalador, y la placa solo entra en la VRF con ella. Para que el SSH responda solo en la gestión, agregue `ssh listen-address 192.0.2.10`.

# Qué hace cada bloque

| Bloque | Qué hace |
|--------|----------|
| `vrf mgmt table 100` | Crea la VRF `mgmt`, que usa la tabla de rutas 100 |
| `interface enp1s0` con `vrf 100` | Pone la placa de gestión en esa VRF, con la dirección que le dio el instalador |
| `interface enp3s0` | El uplink de los suscriptores, en la tabla principal, lado de afuera del CGNAT (`cgnat outside`) |
| `vrf mgmt` con `ip route ...` | Las rutas de la gestión: la default y la red del NOC, las dos por el gateway `192.0.2.1` |
| `router static` | La default de los suscriptores, en la tabla principal, por el upstream |
| `system` > `management` > `vrf mgmt` | Indica que los servicios de gestión del equipo usan esa VRF |

# Qué cambiar para su caso

| En el ejemplo | Cámbielo por | Cuidado |
|---------------|--------------|---------|
| `enp1s0`      | Su placa de gestión | En `show hardware`, debajo de `Reserved for Linux:`, si es solo de Linux |
| `vrf mgmt table 100`, `vrf 100` | El nombre de la VRF y el número de la tabla | El número es el mismo en las dos líneas |
| `192.0.2.1`, `198.51.100.0/24` | El gateway de gestión y la red desde la que usted administra el equipo | La ruta tiene que apuntar a un gateway que la placa de gestión alcance |
| `203.0.113.254` | El upstream de los suscriptores | La default de los suscriptores va en `router static`, la tabla principal |


:::warning
**Usted está cambiando el camino por el que llega al equipo.** Aplique con `commit confirmed 10`, abra una sesión **nueva** por la dirección de gestión y solo entonces confirme con `commit`. Si nada más alcanza el equipo, en 10 minutos deshace todo por sí solo.

:::


:::info
**El IPFIX por UDP generado por el dataplane sale siempre por la tabla principal**, y no sigue a la gestión. Un colector alcanzable solo por la red de gestión necesita una ruta en la tabla principal.

:::

# Cómo aplicar


1. Entre en `configure` y pegue el bloque completo.
2. Ejecute `commit check`. Dice qué falta antes de aplicar (por ejemplo, `management vrf mgmt: no such VRF here`).
3. Ejecute `commit confirmed 10`, abra una sesión nueva por la gestión y ejecute `commit` para confirmar.
4. Ejecute `save`, solo después de confirmar: un `save` dentro de la ventana graba un cambio aún no confirmado.

# Cómo saber si salió bien

```
prisma> show running-config
```

* La placa de gestión aparece con `vrf 100`, y el bloque `system` > `management` con `vrf mgmt`.
* Una conexión **nueva** de SSH por la dirección de gestión abre, y la default de los suscriptores (`0.0.0.0/0` hacia el upstream) está en la tabla principal, sola.


:::success
El equipo responde por SSH por la VRF de gestión, y el tráfico de los suscriptores sale por el upstream, sin competir por la tabla con la gestión.

:::

# Ver también

* [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X) — el paso a paso, qué entra y qué sale, y qué sobrevive a un reboot
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — el bloque `vrf` de una interfaz
