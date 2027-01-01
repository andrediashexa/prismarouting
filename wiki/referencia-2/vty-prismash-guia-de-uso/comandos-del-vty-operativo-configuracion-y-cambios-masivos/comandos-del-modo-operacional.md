# Comandos del modo operacional

Esta página lista los comandos del modo operacional (`prisma>`), el modo en el que comienza la sesión. Úselos para ver el estado del equipo, cerrar sesiones, aplicar revisiones antiguas, actualizar y reiniciar.


:::info
**En pocas palabras:** casi todo aquí solo lee. Los comandos que tocan el equipo (cerrar sesiones, reiniciar, actualizar) dicen quién puede usarlos y, en los más pesados, advierten el costo antes de actuar.

:::

# Ejemplo comentado

```
prisma> ping 8.8.8.8
prisma> traceroute 8.8.8.8 source 200.0.113.10
prisma> mtr 8.8.8.8 count 10
```

Usted prueba el alcance (cualquier cuenta puede). Si necesita cambiar algo, escribe `configure`. Al terminar, `save` graba en disco la configuración vigente.

# Entrar en configuración, ver y monitorear

| Comando | Qué hace |
|---------|----------|
| `configure` | entra en el modo de configuración |
| `show ...` | muestra información (vea la página de comandos `show`) |
| `monitor interface [<nombre>] [interval <segundos>]` | el tráfico de cada interfaz como gráfico en vivo, hasta `q` (vea la página de comandos `show`) |
| `monitor log [...]` | el registro de eventos del equipo a medida que se escribe, hasta Ctrl-C, con los filtros de `show log` |
| `monitor cgnat logging [...]` | cada evento de bloque que exporta el CGNAT, en palabras, a medida que sale; filtra por `subscriber`, `public`, `event`, `pool`, y `raw` muestra también la forma que va en el cable |
| `test policy <política> [route\|rib] <prefijo>` | pasa una ruta para ese prefijo por los términos de una política de `policy-options` e indica qué término la decide, antes de que la política se aplique en algún lugar; con `route`, una ruta descrita con sus atributos; con `rib`, una ruta que tiene el equipo |

# Probar el alcance

| Comando | Qué hace |
|---------|----------|
| `ping <host>` | envía echo requests y muestra lo que volvió. Acepta `count <n>` y `source <dirección>` |
| `traceroute <host>` | el camino hasta un host, una línea por salto. Acepta `count <n>` (tope de saltos) y `source <dirección>` |
| `mtr <host>` | hace ping a todos los saltos del camino e imprime un reporte. Acepta `count <n>` (ciclos) y `source <dirección>` |

Detalles, límites y rechazos: [Probar el alcance: ping, traceroute y mtr](/s/wiki-es/doc/probar-el-alcance-ping-traceroute-y-mtr-c7JmboQq4c).

# Reiniciar sesiones y poner contadores en cero

| Comando | Qué hace | Quién puede |
|---------|----------|-------------|
| `clear bgp <vecino> [soft [in\|out]]` | reinicia una sesión BGP; `soft` reaplica la política sin tirar la sesión | solo administradores |
| `clear ospf process` / `clear ospf neighbor <A.B.C.D>` | rehace el proceso OSPF completo (todas las adyacencias caen juntas) o una adyacencia |             |
| `clear isis adjacency [<system-id>]` | rehace las adyacencias IS-IS, todas o una |             |
| `clear interface counters [<interface>]` | pone en cero los contadores de una interfaz, o de todas, en el plano de datos | solo administradores |
| `clear cgnat subscriber <A.B.C.D>` | cierra todas las sesiones de un suscriptor. Su bloque de puertos no vuelve de inmediato: queda reservado por el hold-down (un tiempo de espera) y se libera después, con el registro de liberación en el log, como en una expiración | los operadores de CGNAT también pueden |
| `clear nat64 subscriber <dirección-IPv6>` | lo mismo, para un suscriptor NAT64, por cualquier dirección de su prefijo |             |
| `clear pppoe session <id>` / `user <nombre>` / `address <A.B.C.D>` / `all` | cierra una sesión PPPoE, las de un usuario, la de una dirección, o todas; los suscriptores vuelven a marcar |             |

# Revisiones y disco

| Comando | Qué hace |
|---------|----------|
| `rollback <0-19>` | carga en la candidata una revisión que ya pasó por commit |
| `save`  | graba en disco la configuración vigente |
| `clear configuration pending` | renuncia a lo que el arranque dejó esperando una placa que el equipo no tiene, para que `save` vuelva a grabar (vea *Commit, rollback y save*) |

# Sistema

| Comando | Qué hace |
|---------|----------|
| `system upgrade`, `system dataplane restart`, `system reboot`, `system shutdown`, `start shell`, `install` | actualizar, reiniciar, apagar e instalar: vea [Comandos de sistema: actualizar, reiniciar y apagar](/s/wiki-es/doc/comandos-de-sistema-actualizar-reiniciar-y-apagar-1Q7bcDsq1u) |
| `exit`  | cierra la sesión |

# Ver también

* [Comandos del VTY: operativo, configuración y cambios masivos](/s/wiki-es/doc/comandos-del-vty-operativo-configuracion-y-cambios-masivos-Sm7TjEZzzS): la visión general
* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX)
* [Commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3)
