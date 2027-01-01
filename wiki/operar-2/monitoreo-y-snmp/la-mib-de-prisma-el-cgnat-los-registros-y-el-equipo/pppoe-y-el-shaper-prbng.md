# PPPoE y el shaper: prBng

Esta página describe `prBng`, la parte de la MIB de Prisma con el plano de control del PPPoE, los servidores RADIUS, los pedidos de CoA y las colas por sesión del shaper.


:::info
**En pocas palabras:** desde la 0.155.3. `prBngState` dice si el PPPoE está en ejecución; `prBngRadiusTable` trae cada servidor RADIUS; `prBngShaper` trae las colas. Alarma sobre un servidor que no responde, no sobre Access-Reject. Los contadores del PPPoE vuelven a empezar cuando se reinicia el plano de control.

:::

# El PPPoE: sesiones, servidores RADIUS y CoA

`prBng` (`.1.22`) trae el plano de control del PPPoE: el mismo `show stat` de accel-ppp que lee `show pppoe summary`, con los contadores que el equipo le agrega.

* **RADIUS** es el servidor que verifica el usuario y la contraseña del suscriptor y dice qué plan tiene.
* **CoA** y **Disconnect** (RFC 5176) son pedidos que envía el RADIUS para cambiar el plan o tirar una sesión ya conectada.

| Objeto | Qué trae |
|--------|----------|
| `prBngState` | `running`, `stopped` (PPPoE configurado y el plano de control detenido: nadie logra conectarse), `notConfigured`, o `noContainers` (equipo que ejecuta el dataplane como unidades de systemd) |
| `prBngUptime` | hace cuánto tiempo está activo el plano de control: los contadores de abajo cuentan a partir de ahí |
| `prBngSessionsActive`, `prBngSessionsStarting` | sesiones activas, y sesiones en negociación. `prBngSessionsActive` es siempre `prBngSessionsStarted` menos `prBngSessionsStopped` |
| `prBngSessionsStarted`, `prBngSessionsStopped` | sesiones que se levantaron, y que cayeron después de levantarse |
| `prBngCoaAcks`, `prBngCoaNaks`, `prBngDisconnectAcks`, `prBngDisconnectNaks` | los CoA y los Disconnect respondidos con ACK y con NAK |
| `prBngDaeDropped` | los pedidos de CoA o Disconnect que no tuvieron ninguna respuesta: un origen que no es un `dynamic-authorization client`, o un secreto equivocado |
| `prBngRadiusTable` (`.1.22.20`) | una fila por servidor de `aaa radius`, indexada por la dirección: el estado (`active` o `failed`, durante el `dead-time`), los Access-Request enviados, los **Access-Accept**, los **Access-Reject**, los que no tuvieron respuesta en el `timeout`, y lo mismo para el accounting |

Cómo leerlo:

* Los contadores **vuelven a cero cuando se reinicia el plano de control** (un commit que cambia el bloque `pppoe`, o una caída). `prBngUptime` muestra cuándo fue.
* En un equipo **sin PPPoE**, `prBngState` dice `notConfigured`, los contadores quedan en cero y la tabla de servidores queda vacía: el equipo responde, no da error.
* Un **Access-Reject** es la respuesta del servidor (contraseña equivocada, suscriptor desconocido o suspendido). Por eso la plantilla lo recolecta y no genera alarma; lo que genera alarma es un servidor que no responde.

# El shaper: la cola de cada sesión

`prBngShaper` (`.1.22.30`) trae los totales del equipo de las colas por sesión del PPPoE. Es el **shaper** el que, de forma predeterminada, aplica el plan de descarga: lo que pasa del plan espera en una cola en vez de descartarse (vea *Cola o descarte* en [Configuración de PPPoE](/s/wiki-es/doc/configuracion-de-pppoe-vICaYDQz0M)).

| Objeto | Qué trae |
|--------|----------|
| `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | lo que aplica el plan en cada sentido: `shaper` (lo que pasa del plan espera en la cola), `policer` (lo que pasa del plan se descarta), o `notConfigured` sin PPPoE |
| `prBngShaperDownSessions`, `prBngShaperUpSessions` | sesiones con la descarga, y con la subida, pasando por el shaper ahora |
| `prBngShaperQueues` | colas con paquetes esperando ahora: suscriptores que envían más que el plan en este momento |
| `prBngShaperQueuedPackets`, `prBngShaperQueuedOctets` | paquetes, y bytes, esperando en todas las colas ahora |
| `prBngShaperPassed`, `prBngShaperDelayed` | paquetes dentro del plan, que pasaron directo, y por encima del plan, que esperaron y salieron |
| `prBngShaperDroppedQueueFull` | descartados con la cola de la sesión llena: el suscriptor pasó del plan durante más tiempo del que guarda la cola. Para eso existe el plan |
| `prBngShaperDroppedCodel` | descartados por CoDel: la forma de avisarle a una conexión TCP que baje al plan |
| `prBngShaperDroppedBoxBuffers` | descartados porque las colas, juntas, ya ocupaban todos los buffers que el equipo reserva para ellas: falta del equipo, no del plan |
| `prBngShaperOctets` | bytes que salieron por el shaper |
| `prBngShaperBuffersHeld`, `prBngShaperBuffersCap` | buffers del dataplane ocupados por las colas ahora, y el máximo que pueden ocupar: un cuarto del total, dividido entre los workers |

Cómo leerlo:

* Los contadores son del equipo entero, con los dos sentidos sumados, y **no retroceden cuando cae una sesión**: el dataplane suma lo que contó la sesión a un total antes de borrarla.
* Vuelven a cero solo cuando se reinicia el **dataplane** (`prSystemDataplaneUptime` muestra cuándo). Un reinicio del plano de control del PPPoE no los pone en cero.
* Una sesión individual no tiene fila en el SNMP: con 16.000 sesiones, una tabla por sesión le costaría al agente cerca de un segundo por consulta. Para una sesión, use `show pppoe session <id>`.

# Ver también

* [La MIB de Prisma: el CGNAT, los registros y el equipo](/s/wiki-es/doc/la-mib-de-prisma-el-cgnat-los-registros-y-el-equipo-vYnrFWZFMB) — la visión general
* [Las alarmas de la plantilla de Zabbix](/s/wiki-es/doc/las-alarmas-de-la-plantilla-de-zabbix-udiAN0sBdB) — las alarmas de PPPoE y del shaper
