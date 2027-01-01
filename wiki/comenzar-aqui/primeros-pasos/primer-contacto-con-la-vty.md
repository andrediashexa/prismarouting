# Primer contacto con la VTY

Esta página explica lo que vale en la VTY (la línea de comandos del equipo) desde el primer comando, y por qué la consola tarda en ofrecer el login en el primer arranque.

# Tres cosas que valen desde el primer comando

| Qué | Cómo funciona |
|-----|---------------|
| Salida larga | Todo `show` más grande que la pantalla se detiene en `--More--`. Espacio muestra la pantalla siguiente, Enter la línea siguiente, `q` o Ctrl-C detienen la salida y no la sesión. `\| no-more` al final del comando muestra todo de una vez |
| Ctrl-C | Borra la línea que se está escribiendo, o interrumpe el comando en curso, y vuelve al prompt. No cierra la sesión. Durante `commit`, `rollback` y la carga de una configuración se ignora |
| Shell | `start shell` abre un shell en el sistema, y `exit` vuelve a la VTY. Solo para `root` y cuentas `prisma-admin`. Vea [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4) |

La VTY corre en un contenedor propio, el plano de gestión, con su cuenta y su rol. Eso no cambia nada de lo que usted escribe. Está explicado en la página de acceso.

# Por qué la consola se queda en silencio en el primer arranque

El equipo solo ofrece el prompt de login después de que el dataplane arrancó. Si el VPP (el motor del dataplane) tarda, el prompt tarda con él. El equipo no se colgó: está esperando.

El motivo es práctico. Una VTY abierta antes de que el dataplane responda no puede leer la configuración del equipo, y el `configure` escrito ahí armaría un candidato incompleto. Mientras tanto, el self-test (la autoprueba de arranque) escribe su informe en la misma consola. El prompt aparece después, completo.


:::info
Si aun así usted entra en un momento en que el dataplane todavía no respondió, el `configure` se niega y lo dice, en lugar de dejarlo trabajar sobre una lectura vacía.

:::

# Ver también

* Vuelva a [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ)
* [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4): dónde cae al entrar, y quién puede cambiar qué
