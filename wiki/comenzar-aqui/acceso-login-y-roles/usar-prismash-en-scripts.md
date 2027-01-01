# Usar prismash en scripts

Esta página muestra cómo llamar a `prismash` (la VTY) desde fuera de una sesión interactiva: un comando a la vez, un lote de comandos o un archivo de configuración.

# Las formas de invocarlo

```sh
prismash                       # sesión interactiva
prismash -c "show cgnat pool"  # un comando y sale
prismash -c "cmd1" -c "cmd2"   # varios comandos en secuencia
prismash --load [arquivo]      # aplica un archivo de configuración guardado
```

* `--load` sin argumento usa `/etc/prisma-routing/prisma-routing.conf`. Es lo que se ejecuta en el arranque, mediante `prisma-routing.service`.
* El código de salida es **1** si cualquier comando falló, y **0** en caso contrario. Eso permite usar `prismash -c` en un script sin depender de buscar patrones de texto en la salida.
* `prismash -c`, `ssh <caixa> "<comando>"` y una salida que no va a una terminal nunca se detienen en `--More--`. La paginación solo existe en una sesión interactiva.

# El lote entra completo, o no entra nada

Si cualquier comando de una misma invocación `prismash -c` es rechazado, el `commit` de esa invocación también se rechaza. El equipo nombra los comandos que no entraron y **no aplica nada**:

```
error: invalid argument: block-size 16: expected 64-32768
error: refusing to commit: 1 statement(s) in this batch were refused
    block-size 16
    NOTHING was applied and this box is unchanged: the candidate this batch
    built is not the configuration it asked for
```

La razón es la misma que la de `--load`, que rechaza un archivo entero en lugar de aplicarlo sin la línea que no entendió. Un lote aplicado sin uno de sus comandos deja a su script y al equipo describiendo configuraciones distintas, y esa diferencia solo aparece después, para quien lea los dos.

El lote sigue ejecutándose hasta el final, a propósito: así todos los rechazos aparecen de una vez y usted los corrige todos antes de ejecutar de nuevo. Nada de lo que venga después llega al equipo, porque el equipo solo cambia en el `commit` y el `commit` fue rechazado.


:::info
Esto vale solo para `prismash -c`. En una sesión interactiva, quien lee el rechazo decide qué hacer con él, y el `commit` escrito después se aplica normalmente. Un `prismash -c` que solo hace consultas tampoco se ve afectado: no hay `commit` en él.

:::

# Rutas

| Ruta | Contenido |
|------|-----------|
| `/etc/prisma-routing/prisma-routing.conf` | Configuración guardada, aplicada en el arranque |
| `/etc/prisma-routing/rollback/` | Revisiones confirmadas con commit (las 20 más recientes) |

Las variables de entorno `PRISMA_CONFIG` y `PRISMA_ROLLBACK` sobrescriben esas rutas.

En los archivos de configuración, `!` inicia un comentario: el resto de la línea se ignora.

# Cómo saber si salió bien

`prismash -c "show cgnat pool"; echo $?` muestra el pool y termina con `0`.

# Ver también

* Vuelva a [Acceso, login y roles](/s/wiki-es/doc/acceso-login-y-roles-ZiA9s69LH4)
