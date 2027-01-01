# show system load: cuánto falta para el límite

Esta página muestra cómo medir qué tan cargado está el reenvío y cuánto más soporta el equipo. Úsela antes de poner más suscriptores en un equipo o cuando sospeche que está en el límite.


:::info
**En pocas palabras:** el uso de CPU no dice nada, porque un worker de VPP marca 100% incluso parado. `show system load` mide lo que hace cada worker en cada vuelta (`vectors/call` y `busy`). El límite del equipo es el del worker **más ocupado**, no la suma. El comando no pone en cero ningún contador.

:::

# Por qué no mirar la CPU

Un **worker** es un thread del dataplane que reenvía paquetes. Queda en *polling* (preguntándole a la placa todo el tiempo si llegó un paquete) y marca 100% de CPU incluso parado.

Lo que dice cuánto falta para el límite es lo que hace en cada vuelta:

* cuántos paquetes lleva por llamada (`vectors/call`): cerca de 1 parado, y hasta 256 en el límite;
* qué fracción de su tiempo va al grafo de reenvío (`busy`).

El límite del equipo es el del worker **más ocupado**, no la suma: el CGNAT ata cada suscriptor al worker que es dueño de su bloque.

# Ejemplo

```
prisma> show system load seconds 10
forwarding load, measured over 10.0 s (no counter cleared)
  worker      pps in  vectors/call     loops/s    busy
  0               29          1.62     2223474    0.1%
  1              290          1.36     2252894    0.4%
  busiest: worker 1, 0.4% busy, 290 pps in
  headroom: not estimated, the busiest worker is under 5% busy
    at this load a packet costs far more than it does under load, so
    pps over busy would mean nothing; the ceiling is measured on the bench
  bench reference: one worker flat out, graph only (lab/ceiling.sh), does
    808 at 1500 B, 1100 at 512 B, 1513 at 64 B, in kpps. The same run in the
    first production VM (hyperthreads, a busy host) gave 130 to 190 at
    1500 B: plan with that figure, not the bench's
buffers  20667 of 430184 in use (4.8%)
```

# Cómo leerlo

| Línea o columna | Qué significa |
|-----------------|---------------|
| `seconds <1-60>` | La ventana de la medición; 5 por defecto |
| `pps in`        | Paquetes por segundo que entran en ese worker |
| `vectors/call`  | Paquetes por llamada: cerca de 1 parado, hasta 256 en el límite |
| `loops/s`       | Vueltas por segundo del worker |
| `busy`          | La fracción de ocupación: el tiempo que va al grafo de reenvío |
| `busiest`       | El worker más ocupado, que es el límite del equipo |
| `headroom`      | El **piso** de lo que el worker más ocupado todavía puede llevar (pps sobre ocupación). Por debajo del 5% de ocupación, no se estima |
| `bench reference` | Cuánto reenvía un worker a toda velocidad, medido en el laboratorio |
| `buffers`       | El uso del pool de buffers |

La pantalla también muestra las pérdidas de las placas en la ventana (`rx-miss`, `rx-no-buf`, `tx-error`).

**Lo normal:** `busy` bajo, `vectors/call` cerca de 1, pérdidas en cero.

**Lo que indica que el equipo se está acercando al límite:** `busy` alto en el worker más ocupado, `vectors/call` subiendo hacia 256, y pérdidas en las placas.

## Por qué a veces no se estima el `headroom`

Con poco tráfico el equipo **no estima**. Con un paquete por llamada, cada paquete cuesta de 10 a 50 veces lo que cuesta bajo carga, y el cociente no significaría nada.

Por encima del 5%, el número que aparece es un **piso**: el costo por paquete baja con la carga, así que el worker lleva más que eso. El techo real se mide en el laboratorio, y no se lee del tráfico en vivo.

## La referencia del banco de pruebas

Debajo del bloque, la **referencia del banco de pruebas** dice cuánto reenvía un worker a toda velocidad, solo por el grafo del CGNAT, por tamaño de trama. Es la medida de una CPU de laboratorio.


:::warning
Medida dentro de la primera VM de producción, la misma prueba dio de 130 a 190 mil paquetes por segundo por worker a 1500 bytes: de cuatro a seis veces menos. **El número para planificar es el de la VM, no el del banco de pruebas.**

:::

# Ver también

* [Los demás show: sistema y versiones](/s/wiki-es/doc/los-demas-show-sistema-y-versiones-DhdtA65wfX) — `show system cpu cores` y `show system tuning advice`
* [Los demás comandos show](/s/wiki-es/doc/los-demas-comandos-show-Vs3dMwFlWy) — la guía de estas páginas
