# La gestión en una VRF propia

Esta página explica `system` > `management` > `vrf`, que pone los servicios del propio equipo (SSH, API, SNMP) en una VRF de gestión. Úselo cuando la tabla principal tiene que quedar libre para la ruta por defecto de los suscriptores.


:::info
**En pocas palabras:** desde la 0.152.4 la gestión puede vivir en una VRF propia. La placa de gestión entra en la VRF como cualquier interfaz, y `system` > `management` > `vrf <nombre>` hace que los servicios del equipo vayan con ella. Vale en el `commit`: use `commit confirmed`.

:::

Una **VRF** es una tabla de enrutamiento separada dentro del mismo equipo, como si fuera otro router.

# Qué cambia

* La placa de gestión entra en una VRF como cualquier interfaz, con sus rutas en el bloque `vrf <nombre>`.
* `system` > `management` > `vrf <nombre>` hace que los servicios del propio equipo vayan con ella. **Sin él**, la placa queda en la VRF y el equipo **no** responde por ella.
* **Con él**, el SSH, la API y el SNMP responden en las direcciones de la VRF.
* Lo que origina el propio equipo — DNS, NTP, descargas del `system upgrade`, notificaciones SNMP, `system` > `logging` — sale por las rutas de la gestión, salvo que la tabla principal tenga una ruta específica hacia el destino.
* El IPFIX por UDP, que envía el plano de datos, sigue saliendo por la tabla principal.

# Dónde está el ejemplo

El ejemplo completo, con la VRF y la placa de gestión, y el caso de la placa de gestión que solo tiene Linux (la virtio de una máquina virtual), están en [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg).

# Cuándo vale y qué se rechaza

* Vale en el `commit` y de nuevo en cada arranque.
* El `commit check` rechaza una VRF que la configuración no crea con `vrf <nombre> table <n>`.
* En el commit que la activa, el `commit check` rechaza una VRF sin ninguna interfaz.


:::warning
**Use** `**commit confirmed**`**.** Si la sesión que hizo el commit pierde el acceso, nadie confirma, y el rollback saca la placa de la VRF y devuelve la gestión a la tabla principal. Sacar la gestión de la VRF termina las sesiones SSH abiertas por ella; el equipo atiende las nuevas por la tabla principal.

:::

# Cómo saber si salió bien

`show system management` muestra la VRF configurada y lo que el sistema tiene en vigor.

# Próximo paso

* [SSH: puerto, direcciones y login del root](/s/wiki-es/doc/ssh-puerto-direcciones-y-login-del-root-km2lVn1Chr)
