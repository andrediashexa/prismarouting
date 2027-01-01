# Rechazos de acceso: SSH y cuentas

Estos dos rechazos lo protegen de quedarse afuera del equipo. En los dos, no se aplica nada.

# `this change locks everybody out`

**Qué significa:** después de este cambio ninguna cuenta entraría por SSH. O ninguna tiene clave autorizada, o la autenticación por contraseña quedaría apagada para todas las que tienen contraseña.

**Qué hacer:** dé una clave a alguna cuenta, o vuelva a permitir contraseña para una que la tenga.

# `this change leaves nobody able to configure the box`

**Qué significa:** alguien todavía entra, pero nadie que entre tiene el rol de administrador. Un operador de CGNAT no concede roles, así que la vuelta sería por un shell de root que tal vez nadie tenga.

**Qué hacer:** dé `role administrator` a otra cuenta antes, o permita el root por SSH.

La consola no cuenta como salida: puede no estar al alcance de quien está configurando. Los comandos de SSH y de cuentas están en [Sistema, SSH, hostname, DNS y cuentas de usuario](/s/wiki-es/doc/sistema-ssh-hostname-dns-y-cuentas-de-usuario-sABItp0rY8).

# Ver también

* [Lo que el commit rechaza, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) — todos los mensajes
