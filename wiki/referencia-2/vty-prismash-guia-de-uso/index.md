# VTY prismash — guía de uso

`prismash` es la VTY única de Prisma Routing: configura CGNAT **y** enrutamiento desde la misma interfaz, con un modelo de configuración candidata al estilo Juniper — usted edita, revisa y solo entonces aplica con `commit`.

```mermaid
flowchart LR
    O["operacional<br/><code>prisma&gt;</code>"] -->|configure| G["configuración<br/><code>[edit]</code>"]
    G -->|nat| N["nat<br/><code>[edit nat]</code>"]
    N -->|cgnat| C["cgnat<br/><code>[edit nat / cgnat]</code>"]
    C -->|"pool NOMBRE"| P["pool<br/><code>[edit nat / cgnat / pool]</code>"]
    N -->|nat64| N6["nat64<br/><code>[edit nat / nat64]</code>"]
    G -->|"interface NOMBRE"| I["interface<br/><code>[edit interface]</code>"]
    G -->|"router ..."| R["enrutamiento<br/><code>[edit router ...]</code>"]
    G -->|system| S["sistema<br/><code>[edit system]</code>"]
    S -->|"dataplane · cpu · memory · hardware · logging · management"| SD["<code>[edit system / dataplane]</code>"]
    G -->|policy-options| PO["política<br/><code>[edit policy-options]</code>"]
    G -->|"user NOMBRE"| U["usuario<br/><code>[edit user]</code>"]
    G -->|"snmp-user NOMBRE"| SU["usuario SNMP<br/><code>[edit snmp user]</code>"]
    G -->|pppoe| PP["PPPoE<br/><code>[edit pppoe]</code>"]
    G -->|aaa| AA["AAA<br/><code>[edit aaa]</code>"]
    P -->|exit| C
    C -->|exit| N
    N6 -->|exit| N
    N -->|exit| G
    SD -->|exit| S
    S -->|exit| G
    I -->|exit| G
    R -->|exit| G
    PO -->|exit| G
    U -->|exit| G
    SU -->|exit| G
    PP -->|exit| G
    AA -->|exit| G
    G -->|exit| O
```

## Modos y prompts

| Modo | Prompt | Cómo entrar | Cómo salir |
|------|--------|-------------|------------|
| Operacional | `prisma> ` | es donde comienza la sesión | `exit` cierra la sesión |
| Configuración | `prisma# [edit] ` | `configure` | `exit`     |
| NAT  | `prisma# [edit nat] ` | `nat`       | `exit`, `up` o `top` |
| CGNAT | `prisma# [edit nat / cgnat] ` | `cgnat`, dentro de `nat` | `exit`, `up` o `top` |
| NAT64 | `prisma# [edit nat / nat64] ` | `nat64`, dentro de `nat` | `exit`, `up` o `top` |
| Pool | `prisma# [edit nat / cgnat / pool residencial] ` | `pool <nombre>`, dentro de `cgnat` — o de `nat64`, con `[edit nat / nat64 / pool <nombre>]` | `exit` vuelve a `cgnat` (o `nat64`); `top` va a la raíz |
| Interface | `prisma# [edit interface enp1s0] ` | `interface <nombre>` | `exit`, `up` o `top` |
| Usuario | `prisma# [edit user joao] ` | `user <nombre>` | `exit`, `up` o `top` |
| Usuario SNMP | `prisma# [edit snmp user nms] ` | `snmp-user <nombre>` | `exit`, `up` o `top` |
| Rutas estáticas | `prisma# [edit router static] ` | `router static` | `exit`, `up` o `top` |
| Bloque de FRR | `prisma# [edit router bgp 65000] ` | `router bgp <AS>`, `router ospf`, `router ospf6`, `router isis <nombre>`, `route-map ...`, `rpki`, `bfd`, `vrf <nombre>` | `exit`, `up` o `top` |
| Sistema | `prisma# [edit system] ` | `system`    | `exit`, `up` o `top` |
| Placa, núcleos, memoria, drivers, log y gestión | `prisma# [edit system / dataplane] ` (el prompt nombra el nivel) | `dataplane`, `cpu`, `memory`, `hardware`, `logging` o `management`, dentro de `system` | `exit` vuelve a `system` |
| Política de enrutamiento | `prisma# [edit policy-options] ` | `policy-options` | `exit`, `up` o `top` |
| PPPoE | `prisma# [edit pppoe] ` | `pppoe`     | `exit`, `up` o `top` |
| AAA  | `prisma# [edit aaa] ` | `aaa`       | `exit`, `up` o `top` |
| RADIUS | `prisma# [edit aaa / radius] ` | `radius`, dentro de `aaa` | `exit` vuelve a `aaa`; `top` va a la raíz |

**El prompt empieza por el nombre del equipo.** En un equipo con el nombre que le da el instalador, o cuyo nombre no se pudo leer, es `prisma`, como en todas las pantallas de esta wiki; después de `hostname borda-01`, la próxima sesión — y la propia sesión que hizo el `commit` — muestra `borda-01> ` y `borda-01# [edit] `. Un nombre de más de 20 caracteres aparece con los 19 primeros y un `~`.

**El prompt nombra el objeto, no solo el tipo de bloque.** `[edit nat / cgnat / pool]` sería el mismo prompt en un equipo con veinte pools: diría que usted está *en* un pool sin decir en cuál, que es justamente la pregunta que usted tiene.

Los bloques anidados aparecen con el más interno al final, separados por `/`, para que se vea qué contiene a qué. Un prompt demasiado largo se trunca por el principio — el final es donde caerá la próxima línea, y es la mitad que vale el espacio.

**Ctrl-C nunca cierra la sesión.** En el prompt, descarta la línea que se estaba escribiendo y muestra un prompt nuevo. Durante un comando, interrumpe el comando y devuelve el prompt. La excepción es mientras se aplica un `commit`, un `rollback` o una carga de configuración: ahí el Ctrl-C se ignora. La pantalla muestra `^C`, y el commit termina y dice lo que hizo, porque una configuración aplicada a medias es peor que una demorada. Para salir, `exit` o Ctrl-D.

`**commit**` **vale en cualquier nivel**, incluso dentro de un pool, de una cuenta y de un usuario SNMP. Después de él usted sigue en el mismo bloque; si la candidata aplicada ya no tiene ese bloque, el equipo lo lleva de vuelta a `[edit]` y lo indica.

## Dónde estoy, y qué ya escribí aquí

```
show this
```

Muestra la configuración de la jerarquía en la que usted está, en la **candidata** — dentro de un pool, el pool; dentro de una interfaz, su bloque completo (direcciones, MTU, VLAN, lado del CGNAT, VRRP y las líneas de enrutamiento); dentro de `system` o de `dataplane`, ese nivel; en la raíz del modo de configuración, la candidata completa.

## Moverse en la jerarquía: `top` y `up`

Dos palabras lo mueven **dentro** del modo de configuración, sin salir de él y sin tocar la candidata:

| Palabra | Qué hace |
|---------|----------|
| `top`   | va a la raíz del modo de configuración, desde cualquier profundidad |
| `up`    | sube un nivel |
| `up <n>` | sube `n` niveles |

```
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial] prefix-inside 100.64.0.0/10
prisma# [edit nat / cgnat / pool residencial] top
prisma# [edit] router bgp 65000
prisma# [edit router bgp 65000] address-family ipv4 unicast
prisma# [edit ...r bgp 65000 / address-family ipv4 unicast] up
prisma# [edit router bgp 65000] top
prisma# [edit]
```

**Ninguna de las dos sale del modo de configuración.** La candidata sigue, el modo de configuración sigue, y usted queda donde indicó. Un pool, una interfaz, una cuenta y un bloque de FRR cuentan **un nivel cada uno** — y por eso `up` sirve para todos.

**Subir más niveles de los que existen se rechaza, no se recorta.** Salir de más niveles de los que usted pidió lo deja en un lugar que no escribió, y la próxima declaración cae ahí:

```
prisma# [edit router bgp 65000] up 2
error: up 2: there are only 1 level(s) below the top here
    'top' goes all the way up in one word
```

Los comandos del VTY y su descubrimiento tienen página propia:

| Página | Qué trae |
|--------|----------|
| [Comandos del VTY: operativo, configuración y cambios masivos](/s/wiki/doc/comandos-del-vty-operativo-configuracion-y-cambios-masivos-Sm7TjEZzzS) | los comandos de cada modo, `replace pattern` y `rename` |
| [Descubrir comandos en el VTY: el ?, las abreviaturas y los rechazos](/s/wiki/doc/descubrir-comandos-en-el-vty-el-las-abreviaturas-y-los-rechazos-5Ua7HWOTAy) | el `?`, las abreviaturas, y las comprobaciones hechas al escribir |

## El ciclo de trabajo

```
configure                    entra en configuración
  ... ediciones ...          modifican la candidata, no la máquina
show configuration compare   lo que cambiaría
commit check                 valida sin aplicar
commit                       aplica
exit                         vuelve al operacional
save                         graba en disco para sobrevivir al arranque
```

**Nada de lo que usted edita llega al equipo antes del** `**commit**`**.** Editar es seguro; aplicar es el paso consciente.

Y `commit` **no** graba en disco — eso lo hace `save`. Una configuración con commit pero sin guardar desaparece en el próximo arranque. Son dos pasos porque son dos decisiones diferentes: *"que rija ahora"* y *"que siga rigiendo después de reiniciar"*.

## Bloques con página propia

Los bloques que tienen muchas declaraciones están documentados aparte, cada uno con la tabla completa de lo que acepta:

| Bloque | Página |
|--------|--------|
| `interface <nombre>` — direcciones, VLAN, VRF, MTU, MAC, lado del CGNAT, VRRP, OSPF e IS-IS en la interfaz, loopbacks, bundles | [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) |
| `pool <nombre>`, dentro de `nat` > `cgnat` | [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) |
| el nivel `cgnat` — logging, timeouts globales, memoria | [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) |
| `router bgp`, `rpki` | [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) |
| `policy-options` — listas, `policy-statement` y términos, aplicados en BGP, en OSPF e IS-IS y en lo que va a la tabla de reenvío | [Política de enrutamiento (policy-options)](/s/wiki-es/doc/politica-de-enrutamiento-policy-options-QBSNhzhSCN) |
| `router static`, OSPF, IS-IS, route-maps, `ssh`, `user`, `snmp`, `dns` | [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) |
| `pppoe` — interfaces de acceso, direcciones, límites, sesiones | [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) |
| `aaa` > `radius` — servidores RADIUS, failover, Disconnect y CoA | [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M) |

# Vea también

* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ) — la VTY aplicada de principio a fin
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg) — direcciones, VLAN, VRF y el resto del bloque de interfaz
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — campo por campo, y cuáles tiran sesiones
* [Configuración de BGP](/s/wiki-es/doc/configuracion-de-bgp-s4fDtTXgPx) — vecinos, peer groups, familias de direcciones, política y RPKI
* [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) — rutas estáticas, IGPs, cuentas y el agente SNMP
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — aplicar, deshacer y grabar
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — todo lo que muestra el equipo
* [Recetas del día a día](/s/wiki-es/doc/recetas-del-dia-a-dia-maiZboGbqY) — tareas listas, sin necesidad de armarlas desde cero
