# Log de eventos: enviarlo al syslog del NOC

Esta página configura los destinos syslog del registro de eventos, ayuda a elegir entre UDP y TCP y muestra cómo verificar que los eventos están llegando.


:::info
**En pocas palabras:** `host <dirección> protocol tcp` en `system` > `logging`, `commit`, `save`. Vale en el momento, sin reiniciar nada. Verifique con `show system logging`.

:::

# 1. Configure los destinos

Necesita una cuenta con `role administrator`. En modo de configuración:

```
configure
 system
  logging
   host 192.0.2.10
   host 192.0.2.11 protocol tcp severity warning
   exit
  exit
 commit
```

La forma completa es `host <dirección> [port <n>] [protocol udp|tcp] [severity <nivel>] [source-address <dirección>] [vrf <nombre>]`:

| Opción | Si no se indica nada | Qué hace por usted |
|--------|----------------------|--------------------|
| `<dirección>` | —                    | el colector, IPv4 o IPv6. **Dirección, nunca nombre**: el equipo cuyo DNS se cayó es justamente el que más necesita enviar los eventos |
| `protocol udp\|tcp` | `udp`                | UDP: un datagrama por evento. TCP: un flujo con encuadre por conteo de octetos (RFC 6587), y no se pierde nada mientras el colector está caído |
| `port <n>` | 514 en UDP, 601 en TCP | el puerto del colector |
| `severity error\|warning\|notice\|info` | `info` (todo)        | el nivel mínimo enviado: ese y los más graves |
| `source-address <dirección>` | la que elija la ruta | la dirección de origen que ve el colector; de la misma familia que el colector |
| `vrf <nombre>` | las rutas del Linux del equipo | la VRF por donde sale el evento; debe ser un `vrf <nombre> table <n>` de la configuración, si no el `commit check` lo rechaza |

* Son hasta cuatro destinos, uno por dirección.
* Un segundo `host` para la misma dirección reemplaza al primero.
* `no host <dirección>` deja de enviarle.
* `show this`, dentro de `logging`, muestra lo que está configurado.

**Vale en el** `**commit**`**, sin reiniciar nada.** El commit dice cuántos destinos quedaron (`logging: 2 remote syslog destination(s)`), el registro gana un evento `settings`, y el vigilante empieza a enviar en menos de un segundo. Ejecute `save` para que la configuración sobreviva al arranque.


:::info
**Un destino nuevo empieza desde ahora.** Lo que ya estaba en el registro antes del commit no se envía; para el pasado, use `show log`. A partir de ahí, cada destino guarda hasta dónde ya recibió.

:::

# 2. Elija UDP o TCP

Quien envía es el propio vigilante de eventos, y su cola es el propio registro. Cada destino guarda su posición, que solo avanza después de un envío que salió bien. Esa posición sobrevive a un reinicio del vigilante y a un reboot.

|     | TCP | UDP |
|-----|-----|-----|
| Colector caído | el equipo reintenta cada 30 s y, cuando vuelve, envía lo que esperó, en orden | el equipo solo nota la falla si el sistema se lo dice (puerto inalcanzable respondido, ruta que no existe) |
| Qué se pierde | nada, mientras el registro cubra el tiempo caído (unos 3000 eventos). Un colector caído por más tiempo pierde lo que ya salió del registro | un colector que simplemente desaparece no se detecta, y lo enviado en ese tiempo se pierde |
| Repetición | una conexión que se cae en medio de un envío puede hacer que el colector vea un evento repetido, nunca un hueco | —   |

Para el NOC que necesita la línea de tiempo completa, use TCP.


:::info
**Con PPPoE, la cabeza del registro de sesiones sale por aquí, en nivel** `**info**`**.** Es la copia fuera del equipo con la que `show pppoe history verify` compara el registro. Un destino con `severity notice` o más grave no la recibe: deje al menos un colector en `info`.

:::

# 3. Gestión en una VRF: por dónde sale el evento

Una **VRF** es una tabla de rutas separada dentro del mismo equipo.

* **Destino sin** `**vrf**`**:** sale por las rutas del Linux del equipo. Con la gestión en una VRF propia (`system` > `management` > `vrf <nombre>`), lo que origina el propio equipo, incluidos estos eventos, sale por las rutas de la gestión, **a menos que** la tabla principal tenga una ruta específica hacia el colector.
* **Destino con** `**vrf <nombre>**`**:** sale siempre por esa VRF, tenga la ruta que tenga la tabla principal.

```
configure
 system
  logging
   host 2001:db8:100::10 protocol tcp source-address 2001:db8:100::2 vrf mgmt
   exit
  exit
 commit
```

Use `vrf` cuando quiera que el camino no dependa de lo que aprenda la tabla principal. Use `source-address` cuando el colector o su firewall filtran por el origen. La gestión en VRF está en [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3) y en [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X).

# Cómo saber si salió bien


1. **Vea si el equipo está entregando.** Cualquier cuenta puede ejecutar:

   ```
   prisma> show system logging
   ```

   Sale una línea por destino, con la dirección, el puerto, el protocolo y el nivel mínimo. Debajo viene lo que el vigilante dijo de él:

   ```
   192.0.2.10:514 udp  info and above
     sending
     sent 12 event(s) since the watcher started, the last at 2026-10-07 14:02:11
   [2001:db8:100::10]:601 tcp  warning and above  from 2001:db8:100::2  vrf mgmt
     ready
     sent 0 event(s) since the watcher started
   ```
2. **Provoque un evento.** Abra una sesión SSH nueva en el equipo: en hasta 10 s el registro gana un `login` en nivel `notice`. Para un destino con `severity warning`, un intento con la contraseña incorrecta genera un `login` en nivel `warning`. En el equipo:

   ```
   prisma> show log kind login last 5
   ```
3. **Vea los dos lados.** Al colector debe llegar la misma línea, con APP-NAME `prisma-routing` y MSGID `LOGIN`. En el equipo, `show system logging` pasa a `sending` y el contador sube.

| Lo que aparece en `show system logging` | Qué quiere decir | Qué hacer |
|---------------------------------------|------------------|-----------|
| `ready`                               | el destino se leyó y todavía no hubo un evento de su nivel para enviar | provoque un evento de su nivel (paso 2) |
| `sending`                             | el último envío salió bien | nada      |
| `not reached: <reason>; tried again every 30 s` | no se alcanzó el colector, con el motivo que dio el sistema (`connection refused`, por ejemplo); en TCP, no se perdió nada de lo que esperaba | revise el colector, el puerto y la ruta hasta él |
| `not forwarding yet: the watcher (prisma-routing-events-watch) has not said` | el vigilante todavía no pasó desde el commit, o está detenido hace más de un minuto | espere algunos segundos; si no cambia, el vigilante está detenido |
| `no remote syslog destination: the record stays on the box ('show log')` | nada configurado en `system` > `logging` | configure un `host` (paso 1 de la configuración) |


:::success
`sending` en `show system logging`, el mismo evento en `show log` y en el colector: el registro de eventos del equipo está saliendo hacia el NOC.

:::

# Próximo paso

[Log de eventos: qué llega al colector](/s/wiki-es/doc/log-de-eventos-que-llega-al-colector-145DBnqPDX)
