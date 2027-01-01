# show interface utilization y monitor interface

Esta página muestra cómo saber cuánto está pasando por un puerto **ahora**, en una muestra de algunos segundos o en vivo. Úsela cuando la pregunta es "¿el enlace está lleno?".


:::info
**En pocas palabras:** `show interface` muestra contadores, que son totales desde el arranque. `show interface utilization` hace varias lecturas, divide por el tiempo y muestra la tasa en bit/s, con un pequeño gráfico. `monitor interface` hace lo mismo en vivo, redibujado cada segundo hasta `q`.

:::

# `show interface utilization`: cuánto está pasando ahora

```
show interface utilization [<nome>] [interval <segundos>] [count <n>]
```

Para saber la tasa hacen falta dos lecturas y la división por el tiempo entre ellas. Por eso este comando **tarda**, y dice cuánto va a tardar antes de empezar:

```
prisma> show interface utilization
  sampling every 2s, 5 time(s) - 10s in total; Ctrl-C stops early

  Interface                             rx            tx  rx history tx history
  enp1s0                       8.40 Mbit/s   3.10 Mbit/s  ▁▁▁▂▁      ▁▁▁▁▁
  enp2s0                     675.56 Mbit/s   1.24 Gbit/s  ▃▄▄▅▄      ▆▇▇█▇

  bars are each interface's share of its own line rate
    enp1s0                     0.8% of 1.00 Gbit/s
    enp2s0                    12.4% of 10.00 Gbit/s
```

| Argumento | Efecto |
|-----------|--------|
| `<nombre>` | Solo las interfaces cuyo nombre empieza así |
| `interval <segundos>` | Tiempo entre muestras; por defecto 2, entre 0,1 y 60 |
| `count <n>` | Cuántas muestras; por defecto 5, entre 1 y 120 |

## Cómo leerlo

| Parte | Qué significa |
|-------|---------------|
| `rx`, `tx` | La tasa recibida y enviada, en bit/s, en el múltiplo en que un operador diría el número |
| `rx history`, `tx history` | Una barra por muestra |
| `bars are each interface's share of its own line rate` | Las barras son la porción de la tasa de línea, y el porcentaje de abajo es real |

* **El tiempo transcurrido se mide, no se supone.** En un equipo cargado (el único en el que la pregunta interesa), dos segundos de espera no son dos segundos, y una tasa calculada con el intervalo nominal estaría mal justo ahí.
* **Cuando el dataplane informa la velocidad del enlace**, la barra es la porción de esa interfaz de su propia tasa de línea, y el porcentaje es real.
* **Cuando no la informa** (una interfaz virtual, por ejemplo), la barra se escala a la mayor muestra de esa ejecución, y el equipo **lo dice**, en lugar de presentar un porcentaje de una capacidad que no conoce.
* El tráfico que se redondearía a nada se dibuja en el nivel más bajo, no en la línea de base: *un hilo de tráfico* y *silencio* son respuestas distintas.
* `Ctrl-C` termina antes del final, y el gráfico sale con lo que ya se muestreó. Si se interrumpe antes de la segunda lectura, no hay tasa que mostrar, y el equipo lo dice en lugar de imprimir ceros.
* Los paquetes descartados durante el muestreo, y un contador que retrocedió porque alguien limpió las interfaces en medio, se informan al final.

# `monitor interface`: lo mismo, en vivo

```
monitor interface [<nome>...] [interval <segundos>]
```

`show interface utilization` responde durante algunos segundos y termina. `monitor interface` es la pantalla que **se queda**: se redibuja en el lugar en cada muestra hasta `q` o `Ctrl-C`, con un gráfico por interfaz para cada sentido. Esta es la pantalla de un puerto que recibe un flujo de 800 kbit/s:

```
monitor interface   every 1s   page 1/1   q quit  l scale  n/p page    07:17:26
pg0   scale 1.00 Mbit/s, auto
  1.00 Mbit/s┤                                      ▂ ▂▂ rx 822.98 kbit/s
             │                                      █▄██    1029 pps
             │                                      ████
            0┤                                      ████ errors 0
  1.00 Mbit/s┤                                           tx 0 bit/s
             │                                              0 pps
             │
            0┤                                      ···· drops 0
```

| Argumento | Efecto |
|-----------|--------|
| `<nombre>` | Esa interfaz. Una palabra que no es el nombre de ninguna vale para todas las que empiezan así. Sin nombre, todas menos `local0` |
| `interval <segundos>` | Tiempo entre muestras; por defecto 1, entre 0,5 y 60 |

| Tecla | Efecto |
|-------|--------|
| `q` o `Ctrl-C` | Sale, y devuelve el terminal exactamente como estaba |
| `l`   | Cambia la escala de todos los gráficos entre la propia y la tasa de línea |
| `n`, espacio, flecha derecha o abajo, Page Down | Página siguiente |
| `p`, `b`, flecha izquierda o arriba, Page Up | Página anterior |

## Cómo leer la pantalla

* **La escala siempre está escrita.** Por defecto cada interfaz usa la suya, redondeada a 1, 2 o 5 veces una potencia de diez. Así un hilo de 10 Mbit/s en un puerto de 10G se ve.
* Con `l`, el gráfico pasa a ser la porción de la tasa de línea, y el título dice, por ejemplo, `line rate 10.00 Gbit/s: rx 12.4% tx 0.1%`. Una interfaz cuya velocidad no informa el dataplane dice `no line rate known` y queda en su propia escala.
* **Junto a cada gráfico:** la tasa más reciente en bit/s y en paquetes por segundo, y los errores y descartes sumados sobre las muestras de la pantalla. Antes de la segunda lectura no hay tasa, y la columna dice `--`, nunca 0.
* **La ventana avanza:** tantas muestras como ancho tiene el terminal, la más nueva a la derecha. Las interfaces que no caben en la altura van a las páginas siguientes, nunca se cortan.
* Cabe en una consola serie de 80 columnas, y en una consola que responde en ASCII el gráfico se dibuja en ASCII.
* **El mismo muestreo que** `show interface utilization`, así que los dos no discrepan sobre una tasa.
* Si el dataplane deja de responder, la pantalla no se cierra: el gráfico retiene la última muestra, y la línea de abajo dice desde cuándo.

**Para ir más allá:** cuando `errors` o `drops` crecen, `show interface drops` dice de qué están hechos los descartes (muchos son esperados en un equipo en servicio), y `show interface <nombre> transceiver` muestra la óptica.

## Límites

* **No es para scripts.** En `prismash -c`, en un pipe o en un archivo, el comando se niega e indica `show interface utilization`, sin escribir ninguna secuencia de control.
* **El costo se midió antes de fijar el valor por defecto de 1 segundo:** con 201 interfaces y tráfico, cada lectura tardó 4 ms y ocupó 2,2 ms del thread principal de VPP, menos del 1% de un núcleo a una lectura por segundo.

# Ver también

* [show interface: las interfaces del dataplane](/s/wiki-es/doc/show-interface-las-interfaces-del-dataplane-EEaPmRFwie) — la visión general
* [show interface drops: por qué descartó la interfaz](/s/wiki-es/doc/show-interface-drops-por-que-descarto-la-interfaz-NEk4ivVnsG)
