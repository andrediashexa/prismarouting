# El estado del equipo: tuning, self-test, commits y trail

Esta página describe los objetos de la MIB de Prisma que dicen si el equipo arrancó como estaba planeado, si pasó la autoprueba, si la configuración en uso está guardada y si el trail de configuración está íntegro.


:::info
**En pocas palabras:** desde la 0.147.1. Estos objetos responden aun con el dataplane detenido. Guarde `prAuditHeadDigest` en la NMS: es lo que muestra si el trail fue reescrito.

:::

# Tuning y self-test

El **tuning** es el ajuste que hace el equipo en el kernel (núcleos aislados, hugepages) para el dataplane. Las **hugepages** son páginas grandes de memoria: el procesador trabaja menos para encontrar cada paquete.

| Objeto | Qué trae |
|--------|----------|
| `prTuningState` | `tuned` (el kernel tiene lo que pidió el tuner), `betweenPlans` (el equipo corre con menos workers que lo planeado hasta el próximo reboot) o `firstBoot` (configuración conservadora hasta el reboot) |
| `prTuningWorkers`, `prTuningWorkersNextBoot` | workers ahora y en el próximo arranque |
| `prTuningIsolated`, `prTuningIsolatedWanted` | CPU aisladas ahora y las que pidió el tuner |
| `prTuningHugepages`, `prTuningHugepagesWanted` | hugepages reservadas ahora y las pedidas. Menos que lo pedido es una memoria del dataplane menor que la planeada |
| `prSelfTestVerdict` | el veredicto del self-test del arranque: `ready`, `readyWithWarnings`, `notForwarding` (sano, pero sin interfaz para reenviar) o `failed` |
| `prSelfTestFailures`, `prSelfTestWarnings`, `prSelfTestRanAt` | fallas, avisos y cuándo se ejecutó |

# Commits

| Objeto | Qué trae |
|--------|----------|
| `prConfigCommits` | configuraciones aplicadas desde el arranque (commits, la carga del arranque, rollbacks, reversiones) |
| `prConfigLastCommitAt`, `prConfigLastCommitBy` | cuándo y quién aplicó la última: `boot` para la carga del arranque, `confirm-expired` para una reversión |
| `prConfigConfirmPending`, `prConfigConfirmDeadline` | un `commit confirmed` esperando confirmación, y cuándo revierte el equipo si nadie confirma |
| `prConfigConfirmReverts` | `commit confirmed` que nadie confirmó y que el equipo revirtió. Casi siempre es un cambio que tiró la sesión de quien lo hizo |
| `prConfigRollbacks` | rollbacks a una revisión anterior |
| `prConfigSavedDiffers` | la configuración en uso no está guardada: un reboot volvería sin los cambios. Falta un `save` |

# El trail de configuración

| Objeto | Qué trae |
|--------|----------|
| `prAuditState` | `intact`, `empty`, `broken` (entrada alterada o eliminada del medio), `truncated` (eliminadas del final) o `incomplete` (escrituras que fallaron) |
| `prAuditEntries`, `prAuditHeadSeq`, `prAuditHeadDigest`, `prAuditLost` | las entradas, la última y su SHA-256, y las perdidas |


:::warning
**Guarde el digest en la NMS.** Un trail reescrito desde cero sigue verificando, y solo la cabeza (`prAuditHeadDigest`) guardada fuera del equipo muestra la diferencia.

:::

# Paquetes por segundo de cada puerto: prInterface

Lo que llena una tarjeta o un worker son **paquetes**, no bits. `prInterfaceTable` trae una fila por interfaz, con el mismo índice (`ifIndex`) de la IF-MIB. Existe desde la 0.165.0.

| Objeto | Qué trae |
|--------|----------|
| `prInterfaceName` | el nombre de la interfaz |
| `prInterfacePacketsIn`, `prInterfacePacketsOut` | paquetes recibidos y enviados, de todos los tipos, como contador |
| `prInterfacePpsIn`, `prInterfacePpsOut` | paquetes por segundo, ya calculados |

* **En la NMS, use los contadores** y deje que ella calcule la tasa. La plantilla de Zabbix ya lo hace así.
* Los valores `Pps` son el promedio desde la lectura anterior del agente (diez segundos o más). Sirven para un `snmpget` a mano. En la primera lectura no aparecen, y eso no significa cero.
* Lo que la tarjeta descartó antes del dataplane no está aquí: está en `ifInDiscards`.

# El enlace entre los procesadores (QPI/UPI): prProcessorLink

En un equipo con dos procesadores, una tarjeta conectada a uno y un worker o memoria en el otro hacen que cada paquete cruce el enlace entre los dos. Existe desde la 0.165.0.

| Objeto | Qué trae |
|--------|----------|
| `prProcessorLinkSent`, `prProcessorLinkReceived` | bytes que cada procesador envió al otro y recibió de él. El índice es el número del procesador más uno |

* La tabla queda **vacía** con un solo procesador, en una máquina virtual, o en un modelo cuyos contadores el equipo no conoce. Vacía no significa sin tráfico.
* La velocidad máxima del enlace no se informa: el equipo no la conoce.
* En los Xeon Scalable (UPI) la lectura sigue la documentación de Intel y todavía no se comparó con una carga conocida.

# Cómo se comportan estos objetos

* El tuning, el self-test y los commits siguen respondiendo **con el dataplane detenido**: es justamente el equipo cuyo dataplane no arrancó el que los necesita.
* Los contadores vuelven a empezar en cada arranque.
* Un grupo que el equipo todavía no tiene (el self-test no se ejecutó, ninguna configuración aplicada desde el arranque) simplemente no aparece, en vez de aparecer en cero.

# Próximo paso

[Los módulos ópticos: prTransceiver](/s/wiki-es/doc/los-modulos-opticos-prtransceiver-hJDsa87ad6)
