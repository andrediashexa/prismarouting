# PPPoE: el registro del plano de control

Esta página muestra cómo leer, en el `show log`, cuándo el plano de control PPPoE arrancó, se detuvo o perdió un servidor RADIUS. Úsela cuando todas las sesiones cayeron a la vez y usted quiere saber por qué.


:::info
**En pocas palabras:** cada arranque y cada parada entra en el registro con el motivo. Un arranque en nivel `warning` es uno que nadie pidió: es el que vale la pena investigar.

:::

# Los comandos

```
prisma> show log kind start
prisma> show log kind exit
prisma> show log kind radius
```

| Comando | Qué muestra |
|---------|-------------|
| `show log kind start` | Los arranques del plano de control PPPoE, con el motivo. |
| `show log kind exit` | Las salidas y paradas, con el código, la señal o quién lo pidió. |
| `show log kind radius` | Cada servidor RADIUS que el plano de control dio por caído, y su regreso. |

# Cómo leer cada evento

| Evento | Ejemplo |
|--------|---------|
| Arranque solicitado por un commit | `the PPPoE control plane (prisma-bng) started again: PPPoE's configuration committed by ana` |
| Salida por falla, con el código o la señal | `the PPPoE control plane (prisma-bng) exited with code 1: accel-pppd was killed by signal 9 (KILL)` |
| El arranque que vino después de ella, sin que nadie lo pidiera | `the PPPoE control plane (prisma-bng) started again, by its restart policy, after it exited: ...` |
| Parada solicitada (commit, actualización, `no pppoe`) | `the PPPoE control plane (prisma-bng) stopped: stopped (SIGTERM): ...` |
| Reinicio en una actualización que regraba los archivos | `... started again: PPPoE's files from an older release (format 6) written again in format 7` |
| Servidor RADIUS caído, y de vuelta | `RADIUS server 192.0.2.10 failed: it did not answer, ...` / `RADIUS server 192.0.2.10 is active again: ...` |


:::warning
Un arranque en nivel `warning` es uno que nadie pidió. Empiece la investigación por él.

:::

# Ver también

* [PPPoE: sesiones, historial y registro](/s/wiki-es/doc/pppoe-sesiones-historial-y-registro-GbLU5TFIXq) — la página que reúne este tema
* [PPPoE: servidores RADIUS (aaa > radius)](/s/wiki-es/doc/pppoe-servidores-radius-aaa-radius-lbjUBAEFFK) — cómo se da por caído un servidor
