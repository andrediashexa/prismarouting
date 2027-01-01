# Modos y prompts de la VTY

Esta página explica en qué modo está usted y cómo leer el prompt. Sirve para quien empieza en la VTY y para quien quiere consultar un prompt específico.


:::info
**En pocas palabras:** el prompt dice el nombre del equipo, el modo y el bloque exacto en el que usted está. Cada bloque tiene una forma de entrar y de salir.

:::

# Ejemplo comentado

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] pool residencial
prisma# [edit nat / cgnat / pool residencial]
```

* `prisma>` es el modo operacional: la sesión empieza aquí.
* `configure` lleva al modo de configuración; el `>` pasa a ser `#` y aparece `[edit]`.
* Cada bloque en el que usted entra se agrega al prompt, separado por `/`, y aparece su nombre (`pool residencial`).

# Modos y prompts

| Modo | Prompt | Cómo entrar | Cómo salir |
|------|--------|-------------|------------|
| Operacional | `prisma> ` | es donde comienza la sesión | `exit` cierra la sesión |
| Configuración | `prisma# [edit] ` | `configure` | `exit`     |
| NAT  | `prisma# [edit nat] ` | `nat`       | `exit`, `up` o `top` |
| CGNAT | `prisma# [edit nat / cgnat] ` | `cgnat`, dentro de `nat` | `exit`, `up` o `top` |
| NAT64 | `prisma# [edit nat / nat64] ` | `nat64`, dentro de `nat` | `exit`, `up` o `top` |
| Pool | `prisma# [edit nat / cgnat / pool residencial] ` | `pool <nombre>`, dentro de `cgnat`, o de `nat64`, con `[edit nat / nat64 / pool <nombre>]` | `exit` vuelve a `cgnat` (o `nat64`); `top` va a la raíz |
| Interfaz | `prisma# [edit interface enp1s0] ` | `interface <nombre>` | `exit`, `up` o `top` |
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

El **FRR** que aparece en la tabla es el programa de enrutamiento que corre dentro del equipo (BGP, OSPF, IS-IS).

# Cómo leer el prompt

* **Empieza por el nombre del equipo.** En un equipo con el nombre que da el instalador, o cuyo nombre no se pudo leer, es `prisma`, como en todas las pantallas de esta wiki. Después de `hostname borda-01`, la próxima sesión, y la misma sesión que hizo el `commit`, muestra `borda-01> ` y `borda-01# [edit] `.
* **Los nombres largos se cortan.** Un nombre de más de 20 caracteres aparece con los 19 primeros y un `~`.
* **Dice el asunto, no solo el tipo de bloque.** Un prompt `[edit nat / cgnat / pool]` sería igual en un equipo con veinte pools: diría que usted está *en un* pool, sin decir en cuál. Por eso aparece el nombre: `[edit interface enp2s0]`. Sin eso, una declaración escrita un bloque después del pretendido caería en la interfaz equivocada, sin aviso.
* **Un prompt largo se corta por el principio.** El final es donde caerá la próxima línea, y es la parte que importa.

# Próximo paso

[Moverse en la VTY: show this, top, up y Ctrl-C](/s/wiki-es/doc/moverse-en-la-vty-show-this-top-up-y-ctrl-c-qzu6IcolKv)
