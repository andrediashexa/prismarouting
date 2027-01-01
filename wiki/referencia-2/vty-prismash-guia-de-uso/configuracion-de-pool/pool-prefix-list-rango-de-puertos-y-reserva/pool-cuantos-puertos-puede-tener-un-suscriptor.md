# Pool: cuántos puertos puede tener un suscriptor

Esta página muestra cómo `block-size`, `max-blocks` e `initial-allocation` definen cuántos puertos recibe cada suscriptor y hasta cuánto puede crecer. Así un pool atiende a la vez a un medidor inteligente y a una casa con mucho uso.


:::info
**En pocas palabras:** el suscriptor empieza con un bloque y gana otro cada vez que llena los que tiene, hasta el `max-blocks`. En un pool BPA, `initial-allocation` hace que empiece con más de un bloque. Un bloque pequeño cuesta más registros en el log.

:::

# Ejemplo: empezar pequeño y crecer

`block-size` y `max-blocks` juntos **ya son un rango**:

```
block-size 64
max-blocks 8
```

* Un suscriptor **empieza con 64 puertos**.
* Solo recibe un segundo bloque cuando llena el primero, y solo entonces un tercero — hasta 8 bloques, 512 puertos.
* El medidor nunca pide el segundo y le cuesta 64 puertos al pool. La casa con mucho uso llega sola a los 512, sin que nadie configure nada para ella.

`show cgnat pool` muestra el rango en puertos, que es la unidad en la que se vende:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```

# Una primera asignación mayor que el escalón

En un pool `mode bpa`, la primera asignación puede ser mayor que el escalón con el que crece el suscriptor. Para empezar con 512 puertos y crecer de 256 en 256, hasta 2560:

```
block-size 256
max-blocks 10
initial-allocation 512
```


1. El bloque es de 256 puertos, y ese es el escalón.
2. `initial-allocation 512` hace que el suscriptor nuevo reciba **dos** bloques ya en el primer paquete.
3. A partir de ahí gana un bloque de 256 cada vez que llena los que tiene, hasta los 10 bloques del `max-blocks`.

`show cgnat pool` muestra el rango a partir de la primera asignación:

```
  per sub      512-2560 ports (starts at 2 blocks, grown one at a time to 10 as each fills)
```

## Lo que el `commit` rechaza en `initial-allocation`

En ninguno de estos casos el número haría lo que dice:

* **puertos que no forman un número entero de bloques** (`initial-allocation 300` con `block-size 256`);
* **más de lo que permite el** `**max-blocks**` (`initial-allocation 4096` con 10 bloques de 256);
* **un pool** `**mode deterministic**`, en el que el primer bloque del suscriptor es el de la fórmula.

## Cómo se comporta

* Cada bloque de la primera asignación se convierte en un registro propio en el log de bloques, exactamente como si se hubiera entregado uno a la vez.
* Cambiar `initial-allocation` vale para los **próximos** suscriptores nuevos y no toca a quien ya tiene bloques. Por eso se aplica en el lugar, sin tirar sesiones.
* Un suscriptor que se queda sin ninguna sesión y vuelve antes de que se libere su bloque recibe de nuevo el mismo primer bloque, y crece desde ahí por los escalones normales. La primera asignación completa es para quien llega sin ningún bloque.

# El costo de un bloque pequeño: volumen de registro

Cada bloque entregado a un suscriptor se convierte en un registro propio en el log de bloques. Una casa que llega a 8 bloques genera 8 registros; con `block-size 512` y un solo bloque, genera 1.

Elija el bloque más pequeño que aún deje a la mayoría de los suscriptores dentro de **un** bloque, y use `max-blocks` para la minoría que necesita más.

# Próximo paso

* [Pool: la reserva de un pool determinístico](/s/wiki-es/doc/pool-la-reserva-de-un-pool-deterministico-uvSffCvkrS)
