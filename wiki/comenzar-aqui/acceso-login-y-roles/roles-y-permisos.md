# Roles y permisos

Esta página explica los roles de las cuentas y lo que exige cada tipo de cambio.


:::info
**En pocas palabras:** los roles son grupos del sistema. `prisma-admin` cambia todo, `prisma-cgnat` solo el CGNAT, y sin grupo la cuenta solo lee.

:::

# Los roles son grupos del sistema

Hay dos capacidades, asignadas a **grupos del sistema**, y no a una base de cuentas propia del appliance. Un appliance que inventa sus propias cuentas es un appliance cuyas cuentas nadie da de baja cuando alguien deja la empresa.

| Grupo | Puede cambiar |
|-------|---------------|
| `prisma-admin` | Todo: enrutamiento, configuración de la propia máquina y CGNAT |
| `prisma-cgnat` | Solo la configuración de CGNAT |
| ninguno de los dos | Solo lectura  |

`root` tiene las dos, porque root habla directamente con el socket del dataplane, y fingir lo contrario sería teatro.

Algo que ningún rol hace: reiniciar o apagar el equipo, aplicar una versión nueva o reiniciar el dataplane. Esas cuatro acciones (`system reboot`, `system shutdown`, `system upgrade <versão>` y `system dataplane restart`) son de `root` y de quien tiene `operator` (desde la 0.149.26). Vea [El operador: reinicio y actualización sin root](/s/wiki-es/doc/el-operador-reinicio-y-actualizacion-sin-root-qm7mnDdg6V).

# Lo que exige cada cambio

| Tipo de cambio | Capacidad exigida |
|----------------|-------------------|
| Pools, `cgnat inside`/`cgnat outside` en las interfaces, timeouts, límites, bypass, forwards, logging | `prisma-cgnat`    |
| Todo lo demás: enrutamiento, direcciones y demás ajustes de interfaz, SSH, cuentas, SNMP, DNS, PPPoE y RADIUS, `system` (placas, núcleos, memoria) y la memoria del CGNAT (`nat` > `cgnat` > `memory`), que es un ajuste de la máquina | `prisma-admin`    |
| `start shell`, `install` | `prisma-admin`    |
| `system reboot`, `system shutdown`, `system upgrade <versão>`, `system dataplane restart` | `root` u `operator` (`prisma-operator`), sea cual sea el rol |
| `system upgrade` sin versión (la consulta) | Cualquier cuenta, incluso de solo lectura |
| `show`, `ping`, `traceroute`, `mtr` | Cualquier cuenta, incluso de solo lectura |

# Cómo lee el equipo las capacidades

* Las capacidades se leen de la pertenencia a grupos **en el momento en que la VTY inicia**, y nunca de algo que el programa guarde. La respuesta tiene que ser la que daría el sistema; si no, dar de baja una cuenta aquí no la daría de baja de verdad.
* Una cuenta que el sistema no logra describir recibe **nada**. Fallar abierto aquí significaría que un NSS (el servicio que describe las cuentas) roto se convertiría en derecho total de configuración.

# Próximo paso

[El operador: reinicio y actualización sin root](/s/wiki-es/doc/el-operador-reinicio-y-actualizacion-sin-root-qm7mnDdg6V)
