# Receta: filtrar la salida de un show

En un equipo con veinte pools y política de BGP, `show running-config` ocupa varias pantallas. Esta receta muestra cómo encontrar la línea que interesa: cualquier `show` acepta un filtro después de una barra vertical.

# Ejemplos

```
show running-config | section interface         el bloque de cada interfaz
show running-config | include mode bpa      solo las líneas con ese texto
show running-config | exclude description       todo, menos las líneas con ese texto
show running-config | include timeout | count   cuántas líneas coinciden
show cgnat top | first 10                       las diez primeras líneas
show log | last 40                              los 40 eventos más nuevos
```

# Los filtros

| Filtro | Qué hace |
|--------|----------|
| `include <texto>` (o `match`) | mantiene las líneas que contienen el texto |
| `exclude <texto>` | quita las líneas que contienen el texto |
| `section <texto>` | mantiene la línea que coincide y todo lo que está indentado debajo de ella |
| `count` | el número de líneas, en lugar de las líneas |
| `first <n>`, `last <n>` | las primeras o las últimas `n` líneas |
| `no-more` | todo de una vez, sin detenerse en `--More--` |

* Los filtros se encadenan, de izquierda a derecha.
* El texto buscado puede tener espacios. Un par de comillas alrededor del texto entero se quita antes de la búsqueda (`section "interface Gi"` busca `interface Gi`).
* Un filtro que no existe se rechaza con la lista de los que existen, nunca se ignora.


:::info
**El filtro no revela secretos.** Se ejecuta sobre lo que el comando ya imprimió, **después** de los ocultamientos: `show running-config | include password` muestra `<set, not shown>`, la misma línea que aparecería sin filtro. Ningún filtro llega al valor detrás de ella.

:::

# La paginación `--More--`

En una sesión interactiva, todo `show` más grande que la pantalla se detiene en `--More--`.

| Tecla | Qué hace |
|-------|----------|
| Espacio | muestra la pantalla siguiente |
| Enter | muestra la línea siguiente |
| `q` o Ctrl-C | termina la salida, no la sesión |

* `| no-more` desactiva la paginación para un comando.
* `prismash -c`, un comando pasado por `ssh` y una salida que no va a un terminal nunca se detienen.
* El paginador es el de la propia VTY, y no `more` ni `less`, que permitirían abrir un shell desde él.

# Ver también

* [Comandos show](/s/wiki-es/doc/comandos-show-yfCeHVInDX)
