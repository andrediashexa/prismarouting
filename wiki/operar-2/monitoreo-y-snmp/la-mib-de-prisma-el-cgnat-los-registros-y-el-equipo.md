# La MIB de Prisma: el CGNAT, los registros y el equipo

La MIB propia del producto, objeto por objeto. Esta página forma parte de [Monitoreo y SNMP](/s/wiki/doc/monitoreo-y-snmp-zQ9bTfrh8z).

## La MIB de Prisma: el CGNAT, los registros de conexión y el equipo

Lo que **no tiene un OID estándar** —los pools del CGNAT, los descartes, el transporte de los registros de conexión, la versión que está ejecutando el dataplane— está en la **PRISMA-ROUTING-MIB**, la MIB del propio producto. A partir de la versión 0.143.4 se sirve sin ninguna configuración más allá de activar el SNMP, y el propio equipo entrega el archivo listo, con el número ya completado:

```
show snmp mib
```

Guarde la salida como `PRISMA-ROUTING-MIB.txt` y cárguela en la NMS: a partir de ahí, en lugar de números, la NMS muestra los nombres: `prPoolUtilisation`, `prLogTransportConnected`, etc.


:::info
**El número es el de Prisma en la IANA: 67033.** Hasta la 0.149.12 la MIB estaba bajo el 32473, que la IANA reserva para documentación y ejemplos (RFC 5612), porque el producto todavía no tenía número propio. Desde la 0.149.13 está bajo el 67033, sin nada que configurar, y nada debajo de él cambió de lugar: quien consulta `.1.3.6.1.4.1.32473` pasa a consultar `.1.3.6.1.4.1.67033`, con los mismos números debajo, y basta con volver a cargar en la NMS el archivo que imprima `show snmp mib`. Quien lo prefiera puede usar el número de su propia organización con `snmp enterprise-number <número>`; `no snmp enterprise-number` vuelve al del producto.

:::

### Los totales del equipo

En los mismos OID de siempre, así que una NMS ya configurada sigue funcionando:

| OID bajo `.1.3.6.1.4.1.<PEN>.1` | Objeto | Significado |
|-------------------------------|--------|-------------|
| `.1.0`                        | `prSubscribers` | suscriptores que tienen un bloque ahora |
| `.2.0`                        | `prPortsInUse` | puertos asignados sumando todos ellos |
| `.3.0`                        | `prPortsHeld` | puertos contenidos en los bloques actualmente retenidos |
| `.4.0`                        | `prSubscribersNearFull` | suscriptores al 90% o más del bloque |
| `.5.0`                        | `prPortRefusals` | puertos rechazados desde que se levantó el dataplane |
| `.6.0`                        | `prPacketsDropped` | paquetes que el CGNAT no dejó pasar desde que se levantó |


:::info
**A partir de la versión 0.143.0,** `**.1.0**` **a** `**.4.0**` **llegan como Gauge, y** `**.5.0**` **y** `**.6.0**` **como Counter**; antes los seis llegaban como Counter, y una NMS que calcula tasas dibujaba cada bajada como un pico falso de "desbordamiento de contador". Si su NMS guardó esos ítems como contador, cámbielos a medidor (gauge). Y `.5.0` ahora es un contador de verdad: suma todos los rechazos desde que se levantó el dataplane, y no solo los de los suscriptores que todavía retienen un bloque.

:::

### Los pools

Una fila por pool, en `prPoolTable` (`.10.1.1.<columna>.<pool>`):

| Objeto | Qué trae |
|--------|----------|
| `prPoolName`, `prPoolMode` | el nombre y el modo: `deterministic(1)` o `dynamic(2)`, que es el pool BPA — la MIB guarda la palabra antigua, y el número no cambió |
| `prPoolBlockSize`, `prPoolInsideAddresses`, `prPoolOutsideAddresses` | el tamaño del bloque y cuántas direcciones de suscriptor y públicas tiene el pool |
| `prPoolBlocksTotal`, `prPoolCapacity`, `prPoolGuaranteed` | cuántos bloques entrega el pool, cuántos suscriptores admite como máximo y cuántos **garantiza** en cualquier worker; es por este que se dimensiona |
| `prPoolSubscribers`, `prPoolBlocksHeld`, `prPoolUtilisation` | cuántos suscriptores y bloques están en uso ahora, y el porcentaje de bloques entregados |
| `prPoolSessions`, `prPoolPortsInUse`, `prPoolSubscribersNearFull` | sesiones abiertas, puertos asignados y suscriptores al 90% o más |
| `prPoolRefusals` | puertos rechazados desde que se creó el pool |
| `prPoolBlocksFree`, `prPoolPortsFree` | lo que todavía **queda por entregar**: bloques que ningún suscriptor tiene, y sus puertos. Un bloque en hold-down sigue contando como en uso, y la reserva no entra. Los puertos ociosos dentro de un bloque que el suscriptor ya tiene no son puertos libres |

Los descartes están en `prDropTable` (`.10.2`), una fila por motivo, con el nodo y el motivo en las mismas palabras de `show cgnat drops`; el total de sesiones del equipo, en `prSessions` (`.10.3.0`).

### Los registros de conexión y el equipo

| Objeto | Qué trae |
|--------|----------|
| `prLogIpfixEnabled`, `prLogIpfixRecords`, `prLogIpfixDropped` | el IPFIX por UDP: activado, registros emitidos, y eventos sin colector adonde ir |
| `prLogTransportTable` (`.11.10`) | los flujos confiables —IPFIX por TCP (1) y syslog (2)—: activado, **conectado**, registros, enviados, volcados en el archivo de spill, **perdidos**, y cuántas veces se reconectó |
| `prSystemRelease`, `prSystemDataplaneBuild` | la versión instalada y la del dataplane que se está ejecutando |
| `prSystemDataplaneCurrent` | si las dos son la misma. **Falso después de una actualización, hasta el próximo reinicio o** `**system dataplane restart**`: el equipo sigue reenviando con la versión antigua, y un `commit` que necesita la nueva se rechaza |
| `prSystemDataplaneUptime` | cuánto tiempo lleva corriendo el dataplane. Más nuevo que el uptime del equipo es un dataplane que se reinició sin él |

### Capacidad, workers, HA, LACP e identidad

A partir de la versión 0.143.1:

| Objeto | Qué trae |
|--------|----------|
| `prSessionsFit` | cuántas sesiones caben todavía en la memoria del CGNAT; el mismo número de `show cgnat memory`. En cero, las sesiones nuevas se rechazan |
| `prWorkerTable` | suscriptores, sesiones y puertos de cada hilo del dataplane, y en `prWorkerBlocksFree` los bloques que todavía quedan en la porción de ese worker. El suscriptor solo toma bloques de la porción de su worker, así que un worker en cero rechaza a los suyos aunque `prPoolBlocksFree` sea positivo: alarma sobre el **menor** `prWorkerBlocksFree` |
| `prBlocksFree`, `prPortsFree` | los mismos dos números, sumados sobre todos los pools |
| `prVrrpTable` | cada router VRRP: interfaz, VR ID, la prioridad anunciada ahora y el estado: `master`, `backup`, `init`. Un cambio de estado es un cambio de rol |
| `prBundleTable` | cada bundle LACP: cuántos miembros configurados y cuántos **transportando tráfico** |
| `prIdentityEntries`, `prIdentityReadAt` | cuántos suscriptores nombra la tabla de identidad, y cuándo se leyó |
| `prRadiusReceived`, `prRadiusApplied`, `prRadiusRefused` | el accounting RADIUS que viene del BNG. Un rechazo suele ser un secreto distinto entre el BNG y el equipo |

Los números del CGNAT los mantiene el propio dataplane en el momento en que cambian, y el agente lee todo de una vez: consultar el equipo no cuesta un barrido de los suscriptores, por grande que sea.

### El estado del propio equipo: tuning, self-test, commits y trail

A partir de la versión 0.147.1:

| Objeto | Qué trae |
|--------|----------|
| `prTuningState` | `tuned` (el kernel tiene lo que pidió el tuner), `betweenPlans` (el equipo funciona con menos workers que los planificados hasta el próximo reinicio) o `firstBoot` (configuración conservadora hasta el reinicio) |
| `prTuningWorkers`, `prTuningWorkersNextBoot` | workers ahora y en el próximo arranque |
| `prTuningIsolated`, `prTuningIsolatedWanted` | CPU aisladas ahora y las que pidió el tuner |
| `prTuningHugepages`, `prTuningHugepagesWanted` | hugepages reservadas ahora y las pedidas. Menos que lo pedido es una memoria del dataplane menor que la planificada |
| `prSelfTestVerdict` | el veredicto del self-test de arranque: `ready`, `readyWithWarnings`, `notForwarding` (sano, pero sin interfaz para reenviar) o `failed` |
| `prSelfTestFailures`, `prSelfTestWarnings`, `prSelfTestRanAt` | fallas, advertencias y cuándo se ejecutó |
| `prConfigCommits` | configuraciones aplicadas desde el arranque (commits, la carga del arranque, rollbacks, reversiones) |
| `prConfigLastCommitAt`, `prConfigLastCommitBy` | cuándo y quién aplicó la última: `boot` para la carga del arranque, `confirm-expired` para una reversión |
| `prConfigConfirmPending`, `prConfigConfirmDeadline` | un `commit confirmed` esperando confirmación, y cuándo el equipo lo revierte si nadie lo confirma |
| `prConfigConfirmReverts` | `commit confirmed` que nadie confirmó y que el equipo revirtió; casi siempre un cambio que tiró la sesión de quien lo hizo |
| `prConfigRollbacks` | rollbacks a una revisión anterior |
| `prConfigSavedDiffers` | la configuración en uso no está guardada: un reinicio volvería sin los cambios. Falta un `save` |
| `prAuditState` | el trail de configuración: `intact`, `empty`, `broken` (entrada alterada o eliminada del medio), `truncated` (eliminadas del final) o `incomplete` (escrituras que fallaron) |
| `prAuditEntries`, `prAuditHeadSeq`, `prAuditHeadDigest`, `prAuditLost` | las entradas, la última y su SHA-256, y las perdidas. **Guarde el digest en la NMS**: un trail reescrito desde cero sigue verificando, y solo la cabeza guardada fuera del equipo muestra la diferencia |

El tuning, el self-test y los commits siguen respondiendo con el dataplane detenido: es justamente el equipo cuyo dataplane no levantó el que más los necesita. Los contadores se reinician en cada arranque. Un grupo que el equipo todavía no tiene (el self-test no se ejecutó, ninguna configuración aplicada desde el arranque) simplemente no aparece, en lugar de aparecer en cero.

### Los módulos ópticos de los puertos

A partir de la versión 0.151.15, `prTransceiver` trae el módulo de cada puerto: lo que muestra `show interface transceiver`, decodificado por el mismo código. Dos tablas, bajo el **ifIndex del puerto en la IF-MIB**: una por módulo y una por carril óptico (uno en un SFP, cuatro en un QSFP).

| Objeto | Qué trae |
|--------|----------|
| `prXcvrStatus` | `ddm` (módulo con diagnóstico), `noDdm`, `copper`, `absent` (caja vacía) o `unreadable` (el driver no lee módulos) |
| `prXcvrVendor`, `prXcvrPartNumber`, `prXcvrSerialNumber`, `prXcvrWavelength` | la identidad; un número de serie nuevo es un módulo reemplazado |
| `prXcvrTemperature`, `prXcvrVoltage` | en centésimas de grado y en milivoltios, con los cuatro límites del módulo al lado |
| `prXcvrState` | el peor nivel de cualquier lectura del módulo: `normal`, `warning`, `alarm`, o `unknown` cuando no graba límites |
| `prXcvrLaneRxPower`, `prXcvrLaneTxPower` | en centésimas de dBm, con los límites al lado y el nivel de cada una (`prXcvrLaneRxLevel`). **Sin luz (0 mW) es -4000**, -40,00 dBm |
| `prXcvrLaneBias` | la corriente del láser, en microamperios |

Un valor que el módulo no entrega, y los límites de quien no tiene límites, **no aparecen**; no aparecen en cero. Los mismos módulos están también en la ENTITY-MIB y la ENTITY-SENSOR-MIB, descritas más arriba; esta tabla se mantiene, en dBm, la unidad que muestra el switch del otro lado, y es en ella donde están las alarmas ópticas de la plantilla de Zabbix.

Hasta la versión 0.155.2, un `snmpget` de esta tabla y de `prSensorThresholdTable` respondía *No Such Instance*, aunque el `snmpwalk` funcionaba, y Zabbix consulta con GET, así que los ítems ópticos de la plantilla quedaban sin valor. A partir de la 0.155.3 las dos responden al GET; la actualización ajusta el `snmpd.conf` y reinicia snmpd por sí sola.

### El PPPoE: sesiones, servidores RADIUS y CoA

A partir de la versión 0.155.3, `prBng` (`.1.22`) trae el plano de control del PPPoE: el mismo `show stat` de accel-ppp que lee `show pppoe summary`, con los contadores que el equipo le agrega.

| Objeto | Qué trae |
|--------|----------|
| `prBngState` | `running`, `stopped` (PPPoE configurado y el plano de control detenido: nadie puede conectarse), `notConfigured`, o `noContainers` (equipo que ejecuta el dataplane como unidades de systemd) |
| `prBngUptime` | cuánto tiempo lleva activo el plano de control: los contadores de abajo cuentan a partir de ahí |
| `prBngSessionsActive`, `prBngSessionsStarting` | sesiones activas, y sesiones en negociación. `prBngSessionsActive` es siempre `prBngSessionsStarted` menos `prBngSessionsStopped` |
| `prBngSessionsStarted`, `prBngSessionsStopped` | sesiones que se establecieron, y que cayeron después de establecerse |
| `prBngCoaAcks`, `prBngCoaNaks`, `prBngDisconnectAcks`, `prBngDisconnectNaks` | los CoA y los Disconnect (RFC 5176) respondidos con ACK y con NAK |
| `prBngDaeDropped` | las solicitudes de CoA o Disconnect que no tuvieron ninguna respuesta: un origen que no es un `dynamic-authorization client`, o un secreto incorrecto |
| `prBngRadiusTable` (`.1.22.20`) | una fila por servidor de `aaa radius`, indexada por la dirección: el estado (`active` o `failed`, durante el `dead-time`), los Access-Request enviados, los **Access-Accept**, los **Access-Reject**, los sin respuesta en el `timeout`, y lo mismo para el accounting |

Los contadores **se reinician desde cero cuando se reinicia el plano de control** —un commit que cambia el bloque `pppoe`, o una caída—, y `prBngUptime` muestra cuándo fue. En un equipo **sin PPPoE**, `prBngState` indica `notConfigured`, los contadores quedan en cero y la tabla de servidores queda vacía: el equipo responde, no da error. Un Access-Reject es la respuesta del servidor —contraseña incorrecta, suscriptor desconocido o suspendido—, por eso la plantilla lo recopila y no genera alarma; lo que genera alarma es un servidor que no responde.

### El shaper del PPPoE: la cola de cada sesión

`prBngShaper` (`.1.22.30`) trae los totales del equipo de las colas por sesión del PPPoE — el shaper que, por defecto, aplica el plan de descarga (`rate-limit download shaper|policer` bajo `pppoe`).

| Objeto | Qué trae |
|--------|----------|
| `prBngShaperDownLimiter`, `prBngShaperUpLimiter` | qué aplica el plan en cada sentido: `shaper` (lo que pasa del plan espera en la cola), `policer` (lo que pasa del plan se descarta), o `notConfigured` sin PPPoE |
| `prBngShaperDownSessions`, `prBngShaperUpSessions` | sesiones con la descarga, y con la subida, pasando por el shaper ahora |
| `prBngShaperQueues` | colas con paquetes esperando ahora: suscriptores enviando más que su plan en este momento |
| `prBngShaperQueuedPackets`, `prBngShaperQueuedOctets` | paquetes, y bytes, esperando en todas las colas ahora |
| `prBngShaperPassed`, `prBngShaperDelayed` | paquetes dentro del plan, que pasaron directo, y por encima del plan, que esperaron y salieron |
| `prBngShaperDroppedQueueFull` | descartados con la cola de la sesión llena: el suscriptor pasó del plan por más tiempo del que la cola guarda — para eso existe el plan |
| `prBngShaperDroppedCodel` | descartados por CoDel: la forma de avisar a una conexión TCP que baje al plan |
| `prBngShaperDroppedBoxBuffers` | descartados porque las colas, juntas, ya ocupaban todos los buffers que el equipo reserva para ellas: falta del equipo, no del plan |
| `prBngShaperOctets` | bytes que salieron por el shaper |
| `prBngShaperBuffersHeld`, `prBngShaperBuffersCap` | buffers del dataplane ocupados por las colas ahora, y el máximo que pueden ocupar: un cuarto del total, dividido entre los workers |

Los contadores son de todo el equipo, los dos sentidos sumados, y **no retroceden cuando una sesión cae**: el dataplane suma lo que la sesión contó a un total antes de eliminarla. Se reinician desde cero solo cuando se reinicia el dataplane (`prSystemDataplaneUptime` muestra cuándo) — un reinicio del plano de control del PPPoE no los pone a cero. Una sesión sola no tiene fila en SNMP: con 16.000 sesiones, una tabla por sesión le costaría al agente cerca de un segundo por consulta. Para una sesión, use `show pppoe session <id>`.

# Ver también

* [Monitoreo y SNMP](/s/wiki/doc/monitoreo-y-snmp-zQ9bTfrh8z) — la página que reúne este tema
