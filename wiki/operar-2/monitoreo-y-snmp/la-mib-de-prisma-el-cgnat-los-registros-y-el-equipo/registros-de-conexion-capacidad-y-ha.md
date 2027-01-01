# Registros de conexión, capacidad y HA

Esta página describe los objetos de la MIB de Prisma para los registros de conexión, la versión del dataplane, la memoria del CGNAT, los workers, el HA, el LACP, la tabla de identidad y el accounting RADIUS.


:::info
**En pocas palabras:** alerte cuando el transporte de registros esté **no conectado** o con registros **perdidos**, cuando `prSystemDataplaneCurrent` sea falso, cuando `prSessionsFit` esté cerca de cero y sobre el **menor** `prWorkerBlocksFree`.

:::

# Los registros de conexión y el equipo

| Objeto | Qué trae |
|--------|----------|
| `prLogIpfixEnabled`, `prLogIpfixRecords`, `prLogIpfixDropped` | el IPFIX por UDP: activado, registros emitidos, y eventos sin colector adonde ir |
| `prLogTransportTable` (`.11.10`) | los flujos confiables, IPFIX por TCP (1) y syslog (2): activado, **conectado**, registros, enviados, volcados en el archivo de spill, **perdidos**, y cuántas veces se reconectó |
| `prSystemRelease`, `prSystemDataplaneBuild` | la versión instalada y la del dataplane que está en ejecución |
| `prSystemDataplaneCurrent` | si las dos son la misma (vea abajo) |
| `prSystemDataplaneUptime` | hace cuánto tiempo corre el dataplane. Más reciente que el uptime del equipo es un dataplane que se reinició sin él |


:::warning
`prSystemDataplaneCurrent` queda **falso después de una actualización, hasta el próximo reboot o** `**system dataplane restart**`. En ese intervalo, el equipo sigue reenviando con la versión antigua, y un `commit` que necesita la nueva se rechaza.

:::

# Capacidad, workers, HA, LACP e identidad

A partir de la versión 0.143.1:

| Objeto | Qué trae |
|--------|----------|
| `prSessionsFit` | cuántas sesiones caben todavía en la memoria del CGNAT, el mismo número de `show cgnat memory`. En cero, las sesiones nuevas se rechazan |
| `prWorkerTable` | suscriptores, sesiones y puertos de cada thread del dataplane, y en `prWorkerBlocksFree` los bloques que todavía quedan en la porción de ese worker |
| `prBlocksFree`, `prPortsFree` | los mismos dos números de libres, sumados sobre todos los pools |
| `prVrrpTable` | cada router VRRP: interfaz, VR ID, la prioridad anunciada ahora y el estado (`master`, `backup`, `init`). Un cambio de estado es un cambio de rol |
| `prBundleTable` | cada bundle LACP: cuántos miembros configurados y cuántos **llevando tráfico** |
| `prIdentityEntries`, `prIdentityReadAt` | cuántos suscriptores nombra la tabla de identidad, y cuándo se leyó |
| `prRadiusReceived`, `prRadiusApplied`, `prRadiusRefused` | el accounting RADIUS que viene del BNG. Un rechazo suele ser un secreto diferente entre el BNG y el equipo |


:::info
El suscriptor solo saca bloques de la porción de su worker. Entonces un worker en cero rechaza a sus suscriptores aun con `prPoolBlocksFree` positivo. Configure la alarma sobre el **menor** `prWorkerBlocksFree`, no sobre la suma.

:::

# Próximo paso

[El estado del equipo: tuning, self-test, commits y trail](/s/wiki-es/doc/el-estado-del-equipo-tuning-self-test-commits-y-trail-tO74ecM6ib)
