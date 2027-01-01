# El servicio de puertas del sistema

Esta página explica cómo la VTY, desde dentro de un contenedor, logra cambiar cosas del sistema (cuentas, SSH, SNMP, reboot) sin tener acceso directo a él.


:::info
**En pocas palabras:** la VTY le **pide** a un servicio del sistema, `prisma-routing-doors`, que ejecuta una lista cerrada de acciones, verifica cada argumento y verifica quién lo pidió. Cada pedido se vuelve una línea en el journal.

:::

# Por qué existe

Desde dentro de un contenedor, la VTY no puede, ni debe poder, modificar el sistema. Lo que necesita hacer ahí se lo **pide** a `prisma-routing-doors`. Piense en una portería: la VTY entrega el pedido, y la portería solo ejecuta lo que está en la lista.

# Lo que pide la VTY

| Lo que pide la VTY | Comando de la VTY que lleva a eso |
|--------------------|-----------------------------------|
| Crear, modificar y eliminar cuentas, sus roles y contraseñas | `user <nome>`, `role`, `password` |
| Claves SSH de una cuenta; verificar y recargar el SSH | `ssh-key` dentro de `user`; `ssh ...` |
| Activar y desactivar el SNMP, y sus archivos | `snmp ...`, `snmp-user <nome>`    |
| Resolvedores DNS   | `dns server <endereço>`           |
| El nombre del equipo | `hostname <nome>`                 |
| Las VRF de Linux y las interfaces dentro de ellas, incluida la de gestión | `vrf` en una interfaz; `system` > `management` > `vrf` |
| Las configuraciones de la API de gestión | `api ...`                         |
| Iniciar, reiniciar y detener el contenedor del PPPoE, releer el RADIUS y cerrar sesiones | `commit` con `pppoe ...` o `aaa ...`; `clear pppoe session` |
| El lado Linux de una interfaz del dataplane: activar, desactivar, MTU, descripción | `interface`, `shutdown`, `mtu`, `description` |
| Devolver la ruta por defecto de gestión después de que una placa cambió de dueño | Ocurre solo                       |
| Grabar el ajuste de arranque después de cambiar `cpu` o `memory` dentro de `system` | `commit`                          |
| Reiniciar y apagar el equipo | `system reboot`, `system shutdown` |
| Actualizar el equipo y reiniciar el dataplane en segundo plano, cuando quien lo pide es la API o una cuenta con `operator` que no es root | `system upgrade`, `system dataplane restart` |

# Las reglas del servicio

| Regla | Qué garantiza |
|-------|---------------|
| Cada pedido tiene un dueño verificado | El servicio lee del kernel quién está pidiendo, lo que no se puede falsificar. Un cambio es de **root**; reiniciar, apagar, `system upgrade` y `system dataplane restart` también de quien tiene `operator` (grupo `prisma-operator`); el PPPoE también de quien tiene el rol de administrador (grupo `prisma-admin`). Las consultas que solo leen las puede hacer cualquier cuenta |
| No es una forma de ejecutar comandos | Un nombre de cuenta nunca se lee como opción o ruta, `root` se rechaza donde la VTY nunca lo envía, y los archivos van solo a un conjunto fijo de rutas |
| Cada pedido es una línea en el journal | Con el comando, quién lo pidió y el resultado, **nunca** la contraseña, cuyo hash pasa por ahí |
| Sin el servicio en marcha | La VTY ejecuta el comando ella misma, así que el equipo sigue funcionando mientras el servicio se reinicia |

# Leer lo que se pidió

En un shell del sistema:

```
journalctl -u prisma-routing-doors
```

# Próximo paso

* [start shell y cuando la gestión no está en servicio](/s/wiki-es/doc/start-shell-y-cuando-la-gestion-no-esta-en-servicio-tl8G1tcnO2)
