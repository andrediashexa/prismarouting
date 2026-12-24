# show log: qué pasó en el equipo

Cómo leer el historial de eventos del equipo. Esta página forma parte de [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX).

## Lo que pasó en el equipo: `show log`

Un solo registro, del equipo entero, escrito por quien actúa — la VTY, la API, el host — y nunca copiado del journal. Por eso las líneas de rutina que llenan el journal (`door: uid 1000: hostname -> 0` cada 2 s, el temporizador del `commit confirmed` que no tiene nada que hacer) no aparecen aquí. Está en `/var/log/prisma-routing/events.log`, en el volumen de registros: sobrevive a reinicios y actualizaciones, y tiene tamaño limitado (dos archivos de 256 KiB, el más antiguo sale).

```
prisma> show log
prisma> show log last 20
prisma> show log since 2h
prisma> show log since 2026-10-05
prisma> show log severity warning
prisma> show log source dataplane
prisma> show log since 1d source vty | match rollback
prisma> show log kind bgp
prisma> show log kind link since 1h
```

Sin `last` ni `since`, los últimos 50. `since` acepta `30m`, `1h`, `2d`, `1w` o una fecha ISO (`2026-10-05`, `2026-10-05T14:00`; sin huso horario es el huso del equipo). `severity` es `error`, `warning`, `notice` o `info` y muestra ese nivel y los más graves. `source` es `vty`, `api`, `host`, `dataplane` o `routing` — quién lo vio. `kind` es lo que es el evento: `commit`, `rollback`, `confirm`, `confirm-expired`, `asked`, `start`, `boot`, `upgraded`, y, desde la 0.152.0, `link`, `transceiver`, `bgp`, `bfd`, `pool`, `collector`, `login`, `settings` y `gave-up`; con PPPoE, `exit` (el plano de control PPPoE se detuvo, con el motivo), `radius` (un servidor RADIUS caído, y de vuelta) y `trail` (la cabeza del trail de sesiones PPPoE, enviada fuera del equipo). Un evento más ancho que la consola se dobla, con la continuación sangrada, como toda línea que imprime la VTY: la primera línea lleva la hora, el nivel, el origen y el comienzo de la frase, y es por ella que el `| match` encuentra el evento. `source` y `severity` eligen eventos enteros.

Lo que registra hoy:

| Evento | Ejemplo |
|--------|---------|
| commit, con comentario y ventana de confirmación | `configuration committed: first pool (by ana, from ssh 192.0.2.7)` |
| rollback aplicado | `rollback to revision 1 committed (by ana, from ssh 192.0.2.7)` |
| `commit confirmed` confirmado o vencido | `a commit confirmed 1 was not confirmed in time: the configuration before it was put back (from the box)` |
| reinicio, actualización, reboot y apagado pedidos | `system dataplane restart asked (by ana, from ssh 192.0.2.7)` |
| actualización concluida | `upgraded from 0.151.13 to 0.151.14 (from the box)` |
| el arranque | `the box booted; the reason recorded: system reboot by ana` |
| cada arranque del dataplane y del enrutamiento, **con la causa** | `the dataplane started again: system dataplane restart asked by ana from ssh 192.0.2.7` |

**La causa de un reinicio se registra antes del reinicio.** Quien lo pide (`system dataplane restart`, `system upgrade`, `system reboot`, desde la VTY o desde la API) escribe el pedido primero; cuando el equipo ve el dataplane o el enrutamiento arriba de nuevo, busca el pedido más reciente antes de ese arranque. Sin pedido, y lejos del arranque del equipo, el arranque sale como `unexpected`, en nivel `warning`: **nadie lo pidió**, y eso es lo que vale la pena investigar (`/var/log/prisma-routing/why-the-dataplane-stopped` suele decir el resto). Un equipo que acaba de llegar a la 0.151.14 no sabe la causa de los arranques anteriores a ella, y no la inventa.

**Lo que el equipo ve pasar (desde la 0.152.0).** Un vigilante en el host (`prisma-routing-events-watch.service`) lee el estado del propio equipo cada 10 s y registra lo que cambió desde la lectura anterior — nunca una línea de log:

| Tipo (`kind`) | Ejemplo |
|-------------|---------|
| `link`: enlace de un puerto, diciendo si no fue administrativo y cuántas subinterfaces cayeron con él | `interface memif1/0: link down, administratively up: the wire or the far end; its 1 sub-interface(s) with it` |
| `link`: `shutdown` en un puerto o subinterfaz | `sub-interface memif1/0.100 is administratively down: shut down by configuration` |
| `transceiver`: módulo insertado, retirado, cambiado; RX o temperatura más allá de un umbral, y de vuelta | `memif1/0: rx power -19.00 dBm, below its low warning (-18.01 dBm)` |
| `bgp`: sesión Established, o saliendo de ella con el motivo del FRR | `BGP session with 10.9.0.2 (AS 65001) left Established: BGP Notification received: Cease/Administrative Shutdown ('maintenance window')` |
| `bfd`: sesión arriba o caída, con el diagnóstico del bfdd | `BFD session with 10.9.0.2 (on veth-a) down: control detection time expired` |
| `pool`: pool CGNAT sin bloques (una vez, mientras rechace), y con bloques libres de nuevo | `CGNAT pool small ran out of blocks: 1 request(s) for a block refused since the last reading, 4 of 4 blocks in use` |
| `collector`: la exportación de log del CGNAT perdió o alcanzó el colector | `the CGNAT log export (syslog) lost its collector 198.51.100.3:601: connecting` |
| `login`: login (por quién, desde dónde, en la VTY o en un shell), logout, login con contraseña equivocada | `failed login as noc (from ssh 127.0.0.1)` |
| `settings`: la configuración de SNMP y de la API aplicada o rechazada por un commit | `the SNMP settings were refused: ...` |
| `gave-up`: el dataplane abandonado, las placas devueltas a Linux, o un `system dataplane restart` que no terminó | `system dataplane restart did not finish: the saved configuration did not load in 180 s` |
| `start` y `exit` del plano de control PPPoE (`component` `bng`): cada arranque con la causa, cada salida con el código o la señal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| `radius`: un servidor RADIUS que el plano de control PPPoE dio por caído, y de vuelta | `RADIUS server 192.0.2.10 failed: it did not answer, and accel-ppp uses the others for its dead-time` |

Un puerto que se cae y vuelve una y otra vez no llena el registro: cuatro cambios en 5 minutos salen uno por uno; a partir de ahí se cuentan, y sale una línea por ventana de 5 minutos — `interface X flapped 37 times in 5 min, not each recorded; it is now link up`. Una ráfaga de contraseñas equivocadas desde la misma dirección, igual. En el primer minuto después de que arranca el dataplane o el FRR, nada de esto se compara: el reinicio ya es un evento, y los puertos que vuelven son el reinicio. Los logins vienen de `/var/log/wtmp` y `/var/log/btmp`, los registros que ya escriben el sshd y el login(1); las placas que quedan con Linux (la de gestión, un puerto sobrante) también se vigilan — su enlace y su módulo, cuando lo hay — y aparecen como `interface <placa> (held by Linux)`, origen `host`.

**Lo que ya estaba mal cuando arrancó el vigilante (desde la 0.152.2).** El vigilante registra cambios, así que una condición que ya existía cuando subió nunca se decía — fue el caso de un puerto con el RX por debajo de la advertencia antes de que el vigilante se ejecutara por primera vez. Ahora la primera lectura de cada arranque también dice lo que **está** mal, una vez, en presente: un puerto activado y sin enlace, un módulo más allá de una advertencia o alarma, una sesión BGP o BFD configurada que no está arriba, un pool sin bloques que rechaza, un colector de la exportación CGNAT no alcanzado.

```
2026-10-07 00:04:12  warning  dataplane  standing at start: enp1s0: rx power
    -14.79 dBm, below its low warning (-13.00 dBm)
```

Reiniciar el vigilante en el mismo arranque no repite nada (el archivo de estado guarda lo que ya se dijo); el próximo arranque dice lo que esté mal entonces. Lo que está bien no se anuncia. Una sesión BGP solo entra después de que el FRR lleva 3 minutos arriba, para no llamar problema a la sesión que todavía está subiendo.

**Seguir en vivo:** `**monitor log**`**.** El registro a medida que se escribe, una línea por evento, hasta Ctrl-C, con los mismos filtros del `show log`:

```
prisma> monitor log
prisma> monitor log severity warning
prisma> monitor log kind bgp last 5
```

`severity`, `source` y `kind` eligen qué se sigue; `last` y `since` qué se muestra antes. Sin ninguno de los dos, empieza ahora. `seconds <n>` se detiene solo después de ese tiempo. Un evento que llega después de su propia hora — el arranque del dataplane, que el host registra cuando lo ve; un login, con la hora del wtmp — aparece cuando llega, con su hora.

**Enviar a un syslog:** `**system**` **>** `**logging**`**.** El registro va a hasta cuatro colectores syslog (RFC 5424, UDP o TCP), cada uno con su nivel mínimo; quien envía es el propio vigilante, a partir del `events.log`, que sirve de cola: un colector TCP que se cayó recibe lo que esperó cuando vuelve, sin perder y sin repetir. Vea la configuración en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) y el paso a paso en [Enviar el log de eventos del equipo al syslog del NOC](/s/wiki-es/doc/enviar-el-log-de-eventos-del-equipo-al-syslog-del-noc-CUCA15bcYb). **No es la exportación de registros del CGNAT** (`nat` > `cgnat` > `logging`), que es el registro de quién usó qué puerto público, para órdenes judiciales: son dos configuraciones y dos flujos separados, y deben ir a colectores diferentes.

El `show logging` sigue siendo el del FRR: la configuración de log de cada daemon de enrutamiento.

# Ver también

* [Comandos show](/s/wiki/doc/comandos-show-yfCeHVInDX) — la página que reúne este tema
