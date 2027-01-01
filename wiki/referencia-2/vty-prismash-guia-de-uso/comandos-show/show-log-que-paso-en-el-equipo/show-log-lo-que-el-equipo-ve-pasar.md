# show log: lo que el equipo ve pasar

Esta página muestra los eventos que observa el propio equipo: enlaces, módulos, sesiones, pools, colectores y logins. Úsela para saber cuándo cayó un puerto, cuándo salió una sesión BGP o cuándo un pool se quedó sin bloques.


:::info
**En pocas palabras:** desde la 0.152.0, un vigilante en el host lee el estado del equipo cada 10 s y registra lo que cambió desde la lectura anterior. Desde la 0.152.2, la primera lectura de cada arranque también dice lo que **ya está** mal.

:::

# Cómo funciona el vigilante

Un vigilante en el host (`prisma-routing-events-watch.service`) lee el estado del propio equipo cada 10 s y registra lo que cambió desde la lectura anterior. Nunca copia una línea de log.

Ejemplo de consulta:

```
prisma> show log kind link since 1h
```

Muestra los cambios de enlace de la última hora.

# Los tipos de evento

| Tipo (`kind`) | Ejemplo |
|-------------|---------|
| `link`: enlace de un puerto, indicando si no fue administrativo y cuántas subinterfaces cayeron con él | `interface memif1/0: link down, administratively up: the wire or the far end; its 1 sub-interface(s) with it` |
| `link`: `shutdown` en un puerto o subinterfaz | `sub-interface memif1/0.100 is administratively down: shut down by configuration` |
| `transceiver`: módulo insertado, retirado, cambiado; RX o temperatura más allá de un umbral, y de vuelta | `memif1/0: rx power -19.00 dBm, below its low warning (-18.01 dBm)` |
| `bgp`: sesión Established, o saliendo de ella con el motivo de FRR | `BGP session with 10.9.0.2 (AS 65001) left Established: BGP Notification received: Cease/Administrative Shutdown ('maintenance window')` |
| `bfd`: sesión levantada o caída, con el diagnóstico de bfdd | `BFD session with 10.9.0.2 (on veth-a) down: control detection time expired` |
| `pool`: pool CGNAT sin bloques (una vez, mientras rechace), y con bloques libres de nuevo | `CGNAT pool small ran out of blocks: 1 request(s) for a block refused since the last reading, 4 of 4 blocks in use` |
| `collector`: la exportación de log del CGNAT perdió o alcanzó el colector | `the CGNAT log export (syslog) lost its collector 198.51.100.3:601: connecting` |
| `login`: login (por quién, desde dónde, en la VTY o en un shell), logout, login con contraseña incorrecta | `failed login as noc (from ssh 127.0.0.1)` |
| `settings`: los ajustes de SNMP y de la API aplicados o rechazados por un commit | `the SNMP settings were refused: ...` |
| `gave-up`: el dataplane abandonado, las placas devueltas a Linux, o un `system dataplane restart` que no terminó | `system dataplane restart did not finish: the saved configuration did not load in 180 s` |
| `start` y `exit` del plano de control PPPoE (`component` `bng`): cada arranque con la causa, cada salida con el código o la señal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| `radius`: un servidor RADIUS que el plano de control PPPoE dio por caído, y de vuelta | `RADIUS server 192.0.2.10 failed: it did not answer, and accel-ppp uses the others for its dead-time` |

**Cómo leer un evento** `**link**`**:** `link down, administratively up` quiere decir que la configuración está levantada y el problema es el cable o el otro lado. `administratively down` quiere decir que alguien hizo `shutdown`.

# Lo que no llena el registro

* **Un puerto que cae y vuelve una y otra vez:** cuatro cambios en 5 minutos salen uno por uno. De ahí en adelante se cuentan, y sale una línea por ventana de 5 minutos: `interface X flapped 37 times in 5 min, not each recorded; it is now link up`.
* **Una ráfaga de contraseñas incorrectas** desde la misma dirección: igual.
* **Justo después de un arranque:** en el primer minuto después de que arranca el dataplane o FRR, nada de esto se compara. El reinicio ya es un evento, y los puertos que vuelven son el reinicio.

# De dónde vienen algunos eventos

* Los logins vienen de `/var/log/wtmp` y `/var/log/btmp`, los registros que ya escriben el sshd y login(1).
* Las placas que quedan con Linux (la de gestión, un puerto sobrante) también se vigilan: su enlace y el módulo, cuando lo hay. Aparecen como `interface <placa> (held by Linux)`, origen `host`.

# Lo que ya estaba mal en el arranque

Desde la 0.152.2. El vigilante registra cambios, así que una condición que ya existía cuando arrancó nunca se informaba. Fue el caso de un puerto con el RX por debajo de la advertencia antes de que el vigilante se ejecutara por primera vez.

Ahora la primera lectura de cada arranque también dice lo que **está** mal, una vez, en presente:

* un puerto activado y sin enlace;
* un módulo más allá de una advertencia o alarma;
* una sesión BGP o BFD configurada que no está levantada;
* un pool sin bloques que está rechazando;
* un colector de la exportación CGNAT no alcanzado.

```
2026-10-07 00:04:12  warning  dataplane  standing at start: enp1s0: rx power
    -14.79 dBm, below its low warning (-13.00 dBm)
```

Cómo leerlo: `standing at start` marca una condición que ya existía cuando arrancó el vigilante.

* Reiniciar el vigilante en el mismo arranque no repite nada: el archivo de estado guarda lo que ya se dijo. El próximo arranque dice lo que esté mal en ese momento.
* Lo que está bien no se anuncia.
* Una sesión BGP solo entra después de que FRR lleva 3 minutos levantado, para no llamar problema a la sesión que todavía está levantando.

# Próximo paso

* [show log: en vivo y en el syslog](/s/wiki-es/doc/show-log-en-vivo-y-en-el-syslog-zaA6cabba5) — seguirlo y enviarlo afuera
