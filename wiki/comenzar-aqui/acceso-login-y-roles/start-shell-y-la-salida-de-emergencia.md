# start shell y la salida de emergencia

Esta página explica quién puede abrir un shell en el sistema del equipo, y las dos salidas que existen para cuando la VTY no inicia.

# `start shell`

Está en el árbol de comandos: TAB y `?` lo ofrecen. Y está **restringido a administradores**. Un shell en este equipo es todas las capacidades a la vez, así que quien no tiene `prisma-admin` es rechazado con el nombre del rol que tiene:

```
error: start shell: permission denied for a read-only account
    membership of prisma-cgnat allows CGNAT configuration, prisma-admin allows
    everything
```

```
error: start shell: permission denied for a cgnat-operator account
    this change needs prisma-admin
```

Esconder el comando nunca fue la frontera; la verificación de capacidad sí lo es. Un comando que el administrador no puede encontrar es un comando que le va a pedir a otra persona. Por eso se ofrece en lugar de esconderse.

## Quien decide es el sistema

Quien abre el shell es el **sistema del equipo**, no la VTY:


1. la VTY verifica el rol y lo pide;
2. el sistema verifica de nuevo, por los grupos de la cuenta, y lo que vale es su respuesta.

Si el sistema lo rechaza, la VTY dice `start shell: the host refused a shell for this account`. Salir del shell vuelve a la VTY, con la configuración candidata intacta.

El límite vale para todo lo que da un shell, no solo para `start shell`. Toda cuenta de la VTY participa en los grupos que abren el dataplane y el enrutamiento. Un shell para una cuenta que no es administradora sería todo lo que su rol le niega.

# Por qué existe una salida de emergencia

Apuntar el shell de login a una aplicación crea un riesgo de bloqueo total: un `prismash` que fallara al iniciar dejaría a nadie capaz de alcanzar la máquina, ni por consola ni por SSH. Por eso hay **dos salidas independientes**, las dos de administrador:


1. Si `prismash` falla al iniciar, `root` y `prisma-admin` caen en un shell, con el motivo impreso.
2. `prismash=off` en el arranque omite la VTY por completo. Esta salida no depende de que `prismash` funcione.

# Ver también

* [Roles y permisos](/s/wiki-es/doc/roles-y-permisos-0hkNhbdbzA)
* Vuelva a [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4)
