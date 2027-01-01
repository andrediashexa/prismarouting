# Pools y descartes

Esta página describe los objetos de la MIB de Prisma para cada pool del CGNAT y para los descartes.


:::info
**En pocas palabras:** una fila por pool en `prPoolTable`. Dimensione por `prPoolGuaranteed` (lo que el pool garantiza en cualquier worker), no por el techo. Los motivos de descarte están en `prDropTable`, con las mismas palabras de `show cgnat drops`.

:::

# `prPoolTable`: una fila por pool

Está en `.10.1.1.<coluna>.<pool>`.

| Objeto | Qué trae |
|--------|----------|
| `prPoolName`, `prPoolMode` | el nombre y el modo: `deterministic(1)` o `dynamic(2)`, que es el pool BPA. La MIB conserva la palabra antigua, y el número no cambió |
| `prPoolBlockSize`, `prPoolInsideAddresses`, `prPoolOutsideAddresses` | el tamaño del bloque y cuántas direcciones de suscriptor y públicas tiene el pool |
| `prPoolBlocksTotal`, `prPoolCapacity`, `prPoolGuaranteed` | cuántos bloques entrega el pool, cuántos suscriptores admite en el techo y cuántos **garantiza** en cualquier worker. Es por este que se dimensiona |
| `prPoolSubscribers`, `prPoolBlocksHeld`, `prPoolUtilisation` | cuántos suscriptores y bloques están en uso ahora, y el porcentaje de bloques entregados |
| `prPoolSessions`, `prPoolPortsInUse`, `prPoolSubscribersNearFull` | sesiones abiertas, puertos asignados y suscriptores en el 90% o más |
| `prPoolRefusals` | puertos rechazados desde que se creó el pool |
| `prPoolBlocksFree`, `prPoolPortsFree` | lo que todavía **queda por entregar**: bloques que ningún suscriptor tiene, y sus puertos |

Sobre `prPoolBlocksFree` y `prPoolPortsFree`:

* un bloque en **hold-down** (el tiempo de espera antes de que un bloque devuelto pueda entregarse de nuevo) todavía cuenta como en uso;
* la reserva no entra;
* los puertos ociosos dentro de un bloque que el suscriptor ya tiene no son puertos libres.

# Descartes y sesiones

* `**prDropTable**` (`.10.2`): una fila por motivo, con el nodo y el motivo en las mismas palabras de `show cgnat drops`.
* `**prSessions**` (`.10.3.0`): el total de sesiones del equipo.

# Próximo paso

[Registros de conexión, capacidad y HA](/s/wiki-es/doc/registros-de-conexion-capacidad-y-ha-elvs8nti37)
