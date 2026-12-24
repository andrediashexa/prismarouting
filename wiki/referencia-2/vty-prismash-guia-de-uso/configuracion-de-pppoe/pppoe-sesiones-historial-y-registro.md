# PPPoE: sesiones, historial y registro

Las sesiones, el historial de quién tuvo cada dirección, dónde acepta PPPoE el equipo y el registro. Esta página forma parte de [Configuración de PPPoE](/s/wiki/doc/configuracion-de-pppoe-vICaYDQz0M).

## Sesiones

| Comando | Qué muestra o hace |
|---------|--------------------|
| `show pppoe sessions` | una línea por sesión: el id, el usuario, la dirección, el límite (download/upload, `-` sin límite) y cuánto tiempo lleva activa; una sesión que todavía se está autenticando dice `start` en lugar del tiempo. Una sesión con IPv6 tiene debajo una línea `ipv6` con el prefijo de la WAN y una `delegated` con el prefijo delegado |
| `show pppoe session <id>` | una sesión completa: los prefijos IPv6, la MAC del CPE, el tráfico y el límite. Para cada sentido limitado por policer, cuántos paquetes dejó pasar y cuántos descartó. Para cada sentido con shaper, lo que está en la cola ahora, cuántos paquetes pasaron directo y cuántos esperaron, cuánto esperaron (promedio y máximo) y lo que se descartó: cola llena, CoDel, o buffers del equipo |
| `show pppoe summary` | si el plano de control PPPoE está en ejecución, cuántas sesiones están activas, iniciando y terminando, cada servidor RADIUS (con `failed` si el plano de control lo dio por caído) y el resumen de la configuración |
| `clear pppoe session <id>` | cierra una sesión; el id es el de la primera columna de `show pppoe sessions`, el mismo `Acct-Session-Id` que recibió el RADIUS |
| `clear pppoe session user <nombre>` | cierra las sesiones de un usuario |
| `clear pppoe session address <A.B.C.D>` | cierra la sesión que tiene esa dirección interna, encontrada en `show pppoe sessions` |
| `clear pppoe session all` | cierra todas       |

Una sesión cerrada envía PADT al CPE y Accounting-Stop al RADIUS; el CPE vuelve a marcar. Las interfaces que el dataplane crea para las sesiones nunca entran en la configuración: son suscriptores marcando, no algo que alguien configuró.

Todo esto también está en la API de gestión (gRPC), con campos tipados: las sesiones, una sesión con sus policers, el resumen con los contadores del historial y de los rechazos, el historial y la verificación de la cadena, y el `clear` por id, usuario, dirección o todas. Los bloques `pppoe` y `aaa` se leen y escriben como campos mediante `GetConfig` y `SetConfig`; los secretos nunca vuelven en una lectura.

## Quién tenía la dirección: el historial de sesiones

Con PPPoE, la dirección interna del suscriptor se entrega en el momento de la marcación, por orden de llegada. El registro del CGNAT (el log de bloques, o la fórmula) indica qué **dirección interna** estaba detrás de una IP pública y un puerto; para saber **qué suscriptor** tenía esa dirección en ese instante, el equipo guarda su propio historial de sesiones. Lo escribe el plano de control al inicio y al final de cada sesión, responda o no algún servidor RADIUS, en `/var/log/prisma-routing/pppoe-sessions.log`, junto al trail de configuración: solo crece, cada línea va al disco antes de que la sesión continúe, y cada una lleva un hash encadenado a la anterior. En una sesión con IPv6, la línea de inicio trae el prefijo de la WAN, y el prefijo delegado entra en una línea propia en el momento en que se delega, repetida al final de la sesión.

| Comando | Qué muestra |
|---------|-------------|
| `show pppoe history address <A.B.C.D> at <hora>` | la sesión que tenía esa dirección interna en ese instante: el usuario, desde cuándo hasta cuándo, el id de la sesión, la MAC y la interfaz de acceso |
| `show pppoe history address <dirección IPv6> at <hora>` | la sesión cuyo prefijo de WAN contiene esa dirección, o cuyo prefijo delegado la contenía en ese instante: el delegado cuenta a partir del momento en que se delegó, no del inicio de la sesión |
| `show pppoe history user <nombre>` | las sesiones de un usuario |
| `show pppoe history session <id>` | una sesión, por su id |
| `show pppoe history since <hora>` | las sesiones que estuvieron activas desde esa hora en adelante |
| `show pppoe history last <n>` | solo las últimas `n` sesiones; también después de un filtro (`user`, `address`, `since`) |
| `show pppoe history verify` | verifica la cadena de hashes e indica la primera línea que no coincide |
| `show cgnat translation <público> <puerto> at <hora>` | en un pool determinístico, las dos etapas a la vez: la dirección interna por la fórmula y la sesión que la tenía en ese instante |

La hora es la del `show log`: una hora ISO con `Z` (la del log de bloques, copiada tal cual), sin zona horaria (la del equipo), o `30m`, `2d` hacia atrás. Las horas que muestra el historial son siempre UTC, como las del log de bloques.

```
prisma> show pppoe history address 100.64.0.11 at 2026-10-13T02:51:00Z
maria.souza held 100.64.0.11
  from 2026-10-13T02:49:02.789Z  to still held
  session 7f3a0c1e00000005  mac 02:aa:00:00:00:05  on enp2s0.100
```

En un pool **dinámico**, el bloque pertenece a quien lo tiene ahora: el `show cgnat translation` responde solo por el ahora y rechaza el `at`. Para un instante pasado, la línea `BLOCK-ALLOC` del log de bloques cuyo rango contiene el puerto da la dirección interna y la hora, y el `show pppoe history address <dirección> at <hora>` da el suscriptor.

El `show pppoe summary` tiene la línea `session trail`: cuántas líneas se escribieron y, en mayúsculas, cuántas **no** se pudieron escribir (volumen lleno, por ejemplo) - cada una es una sesión por la que el equipo no puede responder.


:::warning
Una cadena que coincide prueba que el archivo no fue editado, no que es el mismo archivo. Por eso el equipo envía la cabeza de la cadena fuera de él: cada hora mientras el historial crece, cuando el vigía de eventos arranca, y la última línea de cada mes cuando se rota el archivo, graba un evento `trail` con el `seq` y el `sha256` — y el registro de eventos va a los colectores de syslog configurados en `system` > `logging` y al `WatchEvents` de la API. Para verificar, compare el `head seq` y el `sha256` del `show pppoe history verify` con el último evento `trail` que recibió el colector (`show log kind trail` muestra la copia del propio equipo). Sin un colector de syslog configurado, esa copia no sale del equipo. El equipo nunca borra el historial: una vez al mes el archivo pasa a ser `pppoe-sessions.log.<AAAA-MM>`, y los meses que exceden el plazo de retención pueden ser archivados o eliminados por usted.

:::

## Dónde acepta PPPoE el equipo

**Solo en las interfaces de acceso.** Un PADI, o cualquier trama PPPoE, que llega por una interfaz que no está en el bloque `pppoe` — el uplink, un puerto `inside` del CGNAT — se descarta en el dataplane y se cuenta; nadie responde. Antes de esto, un CPE del lado equivocado del equipo recibía PADO y podía abrir sesión.

**Una MAC pertenece al puerto donde está su sesión.** Si la misma MAC aparece en dos interfaces de acceso (un CPE clonado, o dos OLT con la misma dirección), el equipo **mantiene la sesión que ya existe** y rechaza, contándolos, el descubrimiento y el control de esa MAC que vienen del otro puerto mientras la sesión esté viva. En cuanto el suscriptor se desconecta allí (su PADT), o 60 s después de la última señal de vida de la sesión (el mismo tiempo en que el plano de control la daría por muerta), el otro puerto puede marcar. Sin esto, las dos sesiones existían juntas y cada trama de control iba al puerto que había hablado por último: un suscriptor recibía el control de la sesión del otro.

```
prisma> show pppoe summary
```

Lo rechazado está en el `show bpa pppoe-access` del dataplane, en dos líneas — `discovery` y `session` — con cuántas tramas pasaron, cuántas llegaron por una interfaz que no es de acceso (`not-access`) y cuántas traían una MAC que pertenece a otro puerto (`held`).


:::info
Dos suscriptores **diferentes** con la misma MAC en dos puertos no se atienden al mismo tiempo: el dataplane identifica la sesión por la MAC y por el número de sesión, sin el puerto. El primero se queda; el segundo espera.

:::

## El registro: `show log`

Cada arranque y cada parada del plano de control PPPoE entra en el registro del equipo con el motivo, y también cada servidor RADIUS que el plano de control da por caído, y su regreso:

```
prisma> show log kind start
prisma> show log kind exit
prisma> show log kind radius
```

| Evento | Ejemplo |
|--------|---------|
| arranque solicitado por un commit | `the PPPoE control plane (prisma-bng) started again: PPPoE's configuration committed by ana` |
| salida por falla, con el código o la señal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| el arranque que vino después de ella, sin que nadie lo pidiera | `the PPPoE control plane (prisma-bng) started again, by its restart policy, after it exited: ...` |
| parada solicitada (commit, actualización, `no pppoe`) | `the PPPoE control plane (prisma-bng) stopped: stopped (SIGTERM): ...` |
| reinicio en una actualización que regraba los archivos | `... started again: PPPoE's files from an older release (format 6) written again in format 7` |
| servidor RADIUS caído, y de vuelta | `RADIUS server 192.0.2.10 failed: it did not answer, ...` / `RADIUS server 192.0.2.10 is active again: ...` |

Un arranque en nivel `warning` es uno que nadie pidió: es el que vale la pena investigar.

# Ver también

* [Configuración de PPPoE](/s/wiki/doc/configuracion-de-pppoe-vICaYDQz0M) — la página que reúne este tema
