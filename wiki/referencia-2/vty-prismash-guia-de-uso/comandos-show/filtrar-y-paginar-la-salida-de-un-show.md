# Filtrar y paginar la salida de un show

Esta página muestra cómo filtrar la salida de cualquier `show` con la barra vertical y cómo moverse en una salida más grande que la pantalla. Úsela para encontrar una línea en una configuración grande o para leer un solo bloque.


:::info
**En pocas palabras:** después de `|` vienen filtros como `include`, `exclude`, `section`, `count`, `first`, `last` y `no-more`, y se pueden encadenar. Una salida más grande que la pantalla se detiene en `--More--`. El filtro corre sobre el texto ya enmascarado: las contraseñas siguen ocultas.

:::

# Ejemplos

```
show running-config | section interface
show running-config | include timeout | count
show log | exclude vty | last 20
```

* El primero muestra solo los bloques de interfaz.
* El segundo cuenta cuántas líneas tienen `timeout`.
* El tercero quita las líneas con `vty` y muestra las últimas 20 que quedan.

# Los filtros

| Filtro | Qué hace |
|--------|----------|
| `include <texto>` | Conserva las líneas que contienen el texto |
| `match <texto>` | Lo mismo que `include`, para quien lo escribe así |
| `exclude <texto>` | Descarta las líneas que contienen el texto |
| `section <texto>` | Conserva el bloque que abre la línea que coincide, hasta la próxima línea que empieza en la columna 0 |
| `count` | Cuántas líneas, en lugar de las líneas |
| `first <n>` | Las primeras n líneas |
| `last <n>` | Las últimas n líneas |
| `no-more` | Todo de una vez, sin detenerse en `--More--` |

## Cómo se lee el argumento

* El argumento puede tener espacios: `include mode deterministic` busca esas dos palabras juntas.
* Un par de comillas **alrededor del argumento completo** se quita antes de la búsqueda: `section "interface Gi"` busca `interface Gi`. Así se escribe un pipe en cualquier shell, y nadie lo escribiría de otra forma.
* Una comilla en medio del texto sigue siendo un carácter buscado.

## `section` y la forma de la configuración

`section` sirve a la forma de esta configuración: un bloque es una línea en la columna 0 más todo lo que está sangrado debajo de ella. Es la manera de pedir la configuración de una interfaz, o de un pool, sin leer el equipo entero.

## Lo que se rechaza

* Un filtro que el equipo no conoce se **rechaza**, con la lista de lo que existe, y no se ignora. Ignorarlo respondería la pregunta que nadie hizo, sin nada en la pantalla que dijera que eso fue lo que pasó.
* `first` y `last` sin número, o con algo que no es un número, también se rechazan (`needs a number, not 'x'`).


:::info
**El filtro corre sobre el texto que el comando ya produjo, después de los ocultamientos.** Eso es lo que hace que `show running-config | include password` sea seguro: lo que ve el filtro es `<set, not shown>`, la misma línea que usted vería sin ningún filtro. Ningún filtro alcanza el valor que hay detrás.

La barra vertical solo es un filtro después de un `show`. En una declaración de configuración, es un carácter de expresión regular o de descripción (una lista de AS-path está llena de ellas), y tratarla como filtro cortaría una política en silencio.

:::

# Salida más grande que la pantalla: `--More--`

En una sesión interactiva, un `show` cuya salida pasa la altura de la pantalla se detiene en `--More--`, con la línea `--More-- (space: next page, enter: next line, q: stop)`.

| Tecla | Qué hace |
|-------|----------|
| espacio (o cualquier otra tecla) | La próxima pantalla |
| Enter | La próxima línea |
| `q` o Ctrl-C | Se detiene aquí; el resto no se muestra y la sesión continúa |

* La paginación es automática. No existe un filtro `| more` para pedirla, y escribirlo se rechaza como cualquier filtro que el equipo no conoce.
* `| no-more` apaga la paginación para un comando: `show running-config | no-more`.
* Los filtros siguen valiendo, y la paginación vale para lo que queda de ellos. Entonces `show running-config | include interface` solo se detiene si el resultado filtrado no cabe.

**No pagina:** `prismash -c`, `ssh <conta>@<caixa> "<comando>"` y cualquier salida que no va a un terminal. Un script nunca se queda esperando una tecla.

**Por qué un paginador propio.** El paginador es de la propia VTY, y no el `more` o el `less` del sistema. Los dos tienen un atajo para abrir un shell (`!comando`), y entregar la salida a uno de ellos le daría un shell a una cuenta de solo lectura, que es justamente lo que el equipo no da.

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX) — la visión general y la guía
