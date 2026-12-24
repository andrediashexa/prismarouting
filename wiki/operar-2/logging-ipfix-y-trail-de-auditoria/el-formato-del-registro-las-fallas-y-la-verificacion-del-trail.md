# El formato del registro, las fallas y la verificación del trail

El formato del registro, qué ocurre cuando el equipo se detiene o cae y cómo verificar que el trail no fue alterado. Esta página forma parte de [Logging IPFIX y trail de auditoría](/s/wiki/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy).

# El formato del registro (RFC 8158)

Cada registro exportado tiene estos campos:

| IE  | Nombre | Bits | Obligatorio | Contenido |
|----:|--------|-----:|-------------|-----------|
| 323 | `observationTimeMilliseconds` | 64   | sí          | instante del evento, en UTC |
| 230 | `natEvent` | 8    | sí          | 16, 17 o 12 |
| 8   | `sourceIPv4Address` | 32   | sí          | dirección del suscriptor |
| 225 | `postNATSourceIPv4Address` | 32   | sí          | dirección pública asignada |
| 361 | `portRangeStart` | 16   | sí          | inicio del bloque |
| 362 | `portRangeEnd` | 16   | no          | fin del bloque |
| 283 | `natPoolId` | 32   | no          | índice del pool |

Y un **segundo template**, con dos campos, que lleva el marcador de reinicio:

| IE  | Nombre | Bits | Contenido |
|----:|--------|-----:|-----------|
| 323 | `observationTimeMilliseconds` | 64   | instante en que se escribió el marcador |
| 160 | `systemInitTimeMilliseconds` | 64   | instante en que comenzó esta encarnación del dataplane |


:::warning
**Los registros recolectados por TCP en versiones hasta la 0.34.0 tienen ese campo equivocado.** Llevaban segundos desde el arranque del VPP en lugar de la hora del día — el colector decodificaba una asignación como `00:00:05`. El exportador UDP, que llevaba los mismos eventos, decodificaba la hora correcta.

Tres consecuencias, y la tercera es la que importa para la retención legal:

* los registros de arranques diferentes **no se pueden ordenar**, porque el reloj vuelve a cero en cada reinicio y el log anda hacia atrás;
* los dos transportes no podían corroborarse entre sí, que es la única razón para ejecutar los dos;
* **un pedido que nombra una hora del día — que es todo pedido que este log existe para responder — no podía resolverse.**

Corregido en la **0.35.0**. Un log ya recolectado por TCP puede repararse si se conoce la hora de arranque del equipo; **nada recupera el ordenamiento entre reinicios**. Si usted opera en modo BPA y recolectó por TCP en una versión anterior, trátelo como un problema de retención, no de cosmética.

:::

**Un suscriptor de un** [**pool NAT64**](/s/wiki-es/doc/nat64-suscriptores-solo-ipv6-en-el-mismo-espacio-publico-45g9ORUleS) tiene un template propio, porque IPFIX no tiene un campo que sea "una dirección IPv4 o IPv6". Es la misma tabla con la dirección IPv6 en lugar de la IPv4, como indica la sección 4.6.10 de la RFC 8158 — más el tamaño del prefijo, que la RFC no lista y este equipo necesita: el suscriptor es el prefijo delegado, y solo la dirección nombraría un /128 de él.

| IE  | Nombre | Bits | Contenido |
|----:|--------|-----:|-----------|
| 27  | `sourceIPv6Address` | 128  | el prefijo delegado del suscriptor, dirección de red |
| 29  | `sourceIPv6PrefixLength` | 8    | su tamaño, el `subscriber-length` del pool |

Los demás campos son los mismos y en el mismo orden. En syslog el suscriptor sale como prefijo, `subscriber="2001:db8:1200:ab00::/56"`. Un pool NAT64 determinístico no registra ningún bloque, como el IPv4: el trail de configuración guarda el prefijo IPv6 interno, el `subscriber-length` y el `nat64-prefix`, y con ellos la fórmula responde por cualquier instante.

Los tres valores de `natEvent` usados:

| Valor | Evento |
|------:|--------|
| **16** | bloque asignado (incluye extensión) |
| **17** | bloque liberado |
| **12** | puertos agotados (uno por suscriptor cada 10 segundos) |

# Por qué la liberación es obligatoria

Este es el punto más fácil de perder, y cambia la respuesta jurídica.

```mermaid
sequenceDiagram
    participant B as Bloque B
    Note over B: t0 — asignado al suscriptor X → registro
    Note over B: t1 — liberado por inactividad → REGISTRO OBLIGATORIO
    Note over B: t2 — asignado al suscriptor Y → registro
```

Un juez pregunta quién tenía (IP, puerto en B) en **t1.5**. La consulta natural — *"la última asignación antes de ese instante"* — responde **X**.


:::warning
Es incorrecto: en t1.5 nadie tenía ese bloque. El proveedor entregaría a un suscriptor inocente.

En t0.5 y t2.5 la misma consulta acierta. El error aparece **solo en el hueco**, que es exactamente donde nadie prueba.

:::

Por eso el `natEvent 17` en la liberación es corrección, no capricho.

# Cuando el equipo se detiene, y cuando se cae

El mismo hueco aparece en el reinicio, y por un motivo más común que la inactividad: **todo reinicio planificado** dejaría atrás un bloque retenido en el instante de la detención, sin ninguna liberación.

El paquete de actualización **no** pasa por aquí: cambia los archivos y no reinicia nada, así que los bloques del dataplane antiguo se cierran cuando usted lo reinicie, en el horario que elija. La reinstalación desde el medio sí pasa, porque empieza deteniendo el equipo.

## Detención planificada

Una detención ordenada del dataplane - `system dataplane restart`, `system reboot`, `system shutdown` - **libera todos los bloques antes de salir**. Sale un `natEvent 17` por cada bloque todavía retenido, en todo transporte activo, con la marca del **instante de la detención**.

Lo mismo vale para un pool borrado, o cambiado por un cambio de prefijo o de tamaño de bloque: cada bloque que tenía se cierra con un `natEvent 17` en el instante del cambio, antes de que el pool deje de saber de quién era.

El instante es el de la detención y no uno anterior a propósito: el equipo no observó el momento en que el bloque dejó de usarse, y un registro que adivinara ese momento sería un registro inventado.

## Cuando el colector está atrasado en el momento de la detención

Las liberaciones se escriben en el instante de la detención, pero el colector puede no estar listo para recibirlas todas de una vez. Dos casos, y el segundo es el común:

* un colector lento, o que dejó de leer sin cerrar la conexión;
* un equipo con **muchos bloques retenidos**. La detención escribe una liberación por bloque, de una sola vez, y eso es más de lo que cabe en el socket en una pasada.

En los dos casos los bytes que sobraron **no se pierden** mientras haya dónde escribir: van a un archivo en el disco del propio equipo, `/var/log/prisma-routing/ipfix-spill.bin` para el IPFIX sobre TCP y `/var/log/prisma-routing/syslog-spill.bin` para el syslog, y vuelven en la próxima conexión con el colector, en el orden en que se escribieron. Son los mismos archivos que cubren un colector caído, y cada uno se detiene en su techo.

Lo que esto cambia para quien opera:

* después de un reinicio, parte de las liberaciones puede llegar al colector **algunos segundos después de que el equipo vuelva**, y no en el instante de la detención. La marca de cada registro sigue siendo el instante de la detención, que es lo que responde a una orden judicial;
* mientras la exportación por TCP no vuelva a conectarse, el archivo queda en el disco. Un equipo apagado en forma definitiva deja esos registros ahí - copie el archivo antes de dar de baja el equipo;
* el estado de la exportación muestra, por transporte, cuántos bytes fueron al archivo, cuántos ya volvieron y cuántos se descartaron. El descarte solo ocurre cuando no hay dónde escribir o cuando el archivo llegó a su techo, y se cuenta - nunca es silencioso. Un descarte en la propia detención, cuando el contador muere junto con el proceso, se informa en el registro del sistema con cuántos bytes no pudieron escribirse.

```
show cgnat logging
```


:::info
Medido con el colector leyendo normalmente y 4001 bloques retenidos: 70 kB de liberaciones todavía estaban en el buffer de salida en el instante en que terminó el proceso, cerca de 1500 registros. Todos llegaron al colector en el reinicio siguiente.

:::

## Corte de energía

Un equipo que pierde energía, que es terminado por el kernel por falta de memoria o que entra en pánico **no emite nada** - y no hay nada que hacer al respecto: no existe un instante en que podría haber escrito el registro. Sus asignaciones quedan abiertas.

Por eso la detención ordenada por sí sola **no** resuelve el problema. Cierra los casos que el equipo vio venir, y dejaría a quien lee el log convencido de que toda asignación abierta es una asignación vigente - equivocándose justamente en los equipos que se cayeron.

## El marcador de reinicio

Para separar los dos casos, el equipo anuncia **cuándo comenzó esta encarnación del dataplane**, en un segundo template, en el campo `systemInitTimeMilliseconds` (IE 160) - que la IANA registra exactamente como *"el instante absoluto de la última (re)inicialización del dispositivo IPFIX"*. El anuncio sale cada 30 segundos por UDP, y una vez por boot, al comienzo del flujo, por TCP y por syslog — y una vez más justo después de entregado un spill cuyo techo descartó registros, ya que el anuncio pudo estar entre ellos.

Con eso, una asignación sin liberación pasa a tener tres lecturas, y no dos:

| Lo que tiene el colector | Lectura |
|--------------------------|---------|
| asignación y liberación  | el suscriptor tuvo esos puertos entre los dos instantes - respuesta exacta |
| asignación sin liberación, y el valor del marcador **no** cambió después | **todavía vigente**: el suscriptor tiene esos puertos ahora |
| asignación sin liberación, y el marcador anunció un valor **nuevo** después | **terminó en ese reinicio**: el equipo se cayó reteniendo el bloque y no observó el final. La respuesta honesta es la ventana entre el último registro de la encarnación anterior y el nuevo instante de inicio - no un instante |


:::info
El valor del marcador queda **latched** al inicio del proceso y no se recalcula. Lo que importa es que **cambie** cuando el proceso se sustituye; un valor recalculado en cada envío saltaría con cada ajuste de reloj y se leería como un reinicio que no hubo.

En compensación, un equipo cuyo reloj todavía estaba mal cuando subió el dataplane lleva un valor absoluto incorrecto hasta que se reinicie. Sigue siendo diferente del de la encarnación anterior, que es para lo que lo lee el colector.

:::


:::warning
**Un colector que no conoce el IE 160 sigue viendo asignaciones abiertas y no puede distinguirlas.** Eso no es un defecto del equipo: los registros salen, el segundo template se anuncia junto con el primero, y quien decodifica es el colector. Al elegir o configurar un colector para retención legal, confirme que guarda el `systemInitTimeMilliseconds` por exportador y reprocesa las asignaciones abiertas cuando ese valor cambia.

:::

## Verificar

La línea del marcador aparece en el estado de la exportación, con el template que lo lleva, cuántos salieron ya y el instante de inicio de esta encarnación:

```
show cgnat logging
```

Si el número de marcadores enviados no sale de cero con la exportación activada, el colector no tiene cómo separar los dos casos de arriba - trátelo como que la exportación está rota, no como cosmética.

# Verificar que el trail no fue adulterado

Cada entrada del trail lleva un número de secuencia y un resumen SHA-256 sobre **el resumen anterior y el propio texto**. Cambiar un byte cambia el resumen de esa entrada y de todas las siguientes — una alteración no se puede hacer "cerrar" corrigiendo solo la línea en la que está.

```
show cgnat history verify
  7 entries checked, chain intact
  head  seq 7 sha256 4e98de83…81f4
```

Tres formas en que un trail puede estar mal, y se informan **por separado**:

| Qué se hizo | Qué se informa |
|-------------|----------------|
| se alteró el texto de una entrada | `BROKEN at entry 2` — la entrada entera, y que no coincide con su propio resumen |
| se eliminó una entrada del medio | `BROKEN before entry 4` — la secuencia salta de 2 a 4 |
| se eliminaron entradas del final | `TRUNCATED: the file ends at entry 5 and this dataplane wrote up to 7` |

La **secuencia se verifica antes que el resumen**, y ese orden es el diagnóstico: eliminar una entrada también rompe el resumen de la siguiente, así que un verificador que mirara el hash primero informaría toda eliminación como alteración — de la línea inocente después del hueco, enviando a quien investiga a una línea que nadie tocó.

Las entradas escritas antes de que existiera la cadena siguen siendo legibles y se informan como **no cubiertas**, nunca contadas como limpias. Un archivo sin ninguna entrada encadenada se informa como `no chained entries: nothing here is covered` — nunca como íntegro, porque perder la cadena entera es lo primero que alguien intentaría.


:::info
**Lo que esto prueba, y lo que no prueba.** Detecta un trail que fue **editado**, y dice dónde. Lo que no hace es impedir que alguien con acceso de escritura al archivo **y** a este algoritmo reescriba el trail entero recalculando todos los resúmenes. Una cadena que verifica prueba que el archivo no fue editado — no que es el mismo archivo. Compare el resumen de arriba con la copia en su syslog remoto.

:::

# Lo que se rechaza

**El log por flujo no existe y no va a existir.** Es precisamente lo que el bloque de puertos se hizo para evitar. Un CGNAT que registra cada flujo genera un volumen que ningún proveedor puede guardar durante un año de forma útil.

# Ver también

* [Logging IPFIX y trail de auditoría](/s/wiki/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — la página que reúne este tema
