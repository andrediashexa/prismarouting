# El operador: reinicio y actualización sin root

Esta página muestra cómo dejar que una cuenta reinicie, apague y actualice el equipo sin ser `root`.

# Dar `operator` a una cuenta

`operator` es una línea en el bloque de la cuenta, **al lado** del rol, y no un rol más. Pone la cuenta en el grupo `prisma-operator`, que habilita exactamente las cuatro acciones de sistema (`system reboot`, `system shutdown`, `system upgrade <versão>` y `system dataplane restart`) y nada más de lo que hace root: ni shell, ni gestionar cuentas.

```
configure
 user prisma-web
  role administrator
  operator
  exit
 commit
```

* Un `administrator` **no** es operador solo por ser administrador. Una cuenta de solo lectura de un NOC **puede** ser la que reinicia el equipo.
* `no operator` lo quita de nuevo. `root` no acepta la línea: ya puede hacer todo eso por ser root.
* Es un grupo del sistema, como los roles: desactivar la cuenta en el sistema quita el permiso con ella.
* El grupo `prisma-operator` lo crea el primer commit que le da `operator` a alguien. A partir de la 0.150.0 el instalador ya lo crea.

Quien no tiene `operator` recibe el rechazo antes de que ocurra nada, con el motivo y el grupo que habilita la acción: `prisma-operator`.

# La consulta de versiones es libre

`system upgrade` sin versión solo indica qué versión ejecuta el equipo y cuál es la más nueva publicada. No cambia nada, así que **cualquier cuenta** puede hacerlo.

La lee el sistema del equipo, porque la red de la VTY termina en el backplane (la red interna del equipo) y no alcanza el sitio de releases. Hasta la 0.149.25 esa consulta fallaba ahí para todos.

# En la API

`WhoAmI` dice `can_operate`, y las cuentas leídas por `GetConfig` traen `operator`. Lo que cada rol puede llamar por la API está en [API de gestión (gRPC) — para quien integra](/s/wiki-es/doc/api-de-gestion-grpc-para-quien-integra-rPfqyevXTu).

# Cómo saber si salió bien

Por la API, `WhoAmI` de esa cuenta dice `can_operate`, y la cuenta aparece con `operator` en `GetConfig`.

# Próximo paso

[Una cuenta común necesita alcanzar el dataplane](/s/wiki-es/doc/una-cuenta-comun-necesita-alcanzar-el-dataplane-2VD0kp5uck)
