# Empezar pequeño y hacer crecer solo a quien lo necesita

Esta página muestra cómo un pool dinámico atiende, al mismo tiempo, a un aparato que usa pocos puertos y a una casa que usa muchos, sin desperdiciar puertos.


:::info
**En pocas palabras:** `block-size` y `max-blocks` juntos forman un **rango de puertos por suscriptor**. Quien usa poco se queda con un bloque pequeño; quien usa mucho recibe bloques, uno a la vez. El costo es más registros en el log.

:::

# El rango de puertos por suscriptor

```
configure
 nat
  cgnat
   pool residencial
    block-size 64
    max-blocks 8
    exit
   exit
  exit
 commit
```

Con esto:

* un medidor inteligente se queda con **64 puertos** y nunca pide el segundo bloque;
* una casa con uso intenso llega sola a los 512, un bloque a la vez, a medida que llena cada uno, sin que nadie configure nada para ella.

Con un bloque único de 512 puertos, el medidor le costaría al pool los mismos 512.

`show cgnat pool` muestra el rango en puertos:

```
  per sub      64-512 ports (1-8 blocks, grown one at a time as each fills)
```


:::warning
`block-size` **reconstruye el pool** y tira todas sus sesiones. `max-blocks` no. Cambiar los dos a la vez es un cambio de mapeo, y el `commit` lo rechaza hasta que se pida por su nombre.

:::

# Una primera asignación mayor

Si todo suscriptor nuevo necesita más de un bloque desde el inicio, `initial-allocation <puertos>` entrega de una vez una primera asignación mayor. Después, el crecimiento sigue un bloque a la vez a partir de ella.

Ejemplo: "primero 512, después de 256 en 256" es `block-size 256`, `max-blocks 10` e `initial-allocation 512`.

Reglas de `initial-allocation`:

* el valor tiene que ser un número entero de bloques y no puede pasar de `max-blocks`;
* vale solo en pool **dinámico**;
* se aplica sin reconstruir y cambia lo que recibe el **próximo** suscriptor nuevo, sin tocar a quien ya tiene bloque;
* cada bloque de esa primera asignación es un `natEvent 16` propio;
* `show cgnat pool` pasa a mostrar el rango a partir de ella.

# El precio del bloque pequeño

El costo es **volumen de registro**: cada bloque entregado se convierte en un registro propio en el log. La casa que llega a ocho bloques genera ocho registros donde un bloque grande generaría uno.

Regla práctica: elija el **bloque más pequeño que todavía deje a la mayoría de los suscriptores dentro de uno solo**, y use `max-blocks` para la minoría.

# Cómo saber si salió bien

`show cgnat pool` muestra la línea `per sub` con el rango que usted quería, por ejemplo `64-512 ports (1-8 blocks, ...)`.

# Próximo paso

[Dónde caen los bloques extra](/s/wiki-es/doc/donde-caen-los-bloques-extra-5hackaBxRy)
