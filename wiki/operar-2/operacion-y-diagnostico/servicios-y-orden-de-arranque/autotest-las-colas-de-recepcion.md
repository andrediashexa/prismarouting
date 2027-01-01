# Autotest: las colas de recepción

Esta página explica la línea `rx queues` del autotest de arranque. Dice cuántas colas de recepción **abrió realmente** cada placa, y no solo cuántas se pidieron.


:::info
**En pocas palabras:** cada cola de recepción de una placa se entrega a un **worker** (un núcleo de la CPU dedicado a reenviar paquetes). Una placa con menos colas que workers deja núcleos parados: el equipo reenvía, pero con una fracción de lo que podría hacer el procesador.

:::

# Cómo se hace el pedido

El ajuste de arranque dimensiona los workers según el procesador y pide una cola por worker, limitado a lo que informó la placa. El autotest lee, del dataplane en ejecución, cuántas colas abrió cada placa, y lo compara con el pedido.

# Las cuatro formas de la línea

**Todo bien:**

```
  [ ok ] rx queues: 1 of 1 on enp6s0, as requested (1)
```

`1 of 1` es lo que abrió la placa y el máximo que tiene. El nombre es el que el dataplane le da a la placa, que es el nombre que tenía en Linux.

**Menos colas que las pedidas (aviso):**

```
  [warn] rx queues: 1 of 1 on enp6s0, 4 requested
         the tuner asked for one queue per worker, capped at
         what the card reported, and the dataplane opened 1:
         at most 1 worker(s) receive from this card, and the
         other workers receive nothing from it.
```

Solo ese número de workers recibe de esa placa, y los demás no reciben nada de ella. El equipo reenvía, pero con una fracción de lo que podría hacer el procesador.

**Ninguna cola abierta (falla):** el driver rechazó la placa y no abrió ninguna cola, aunque el dataplane todavía liste la cantidad con la que fue configurada. El autotest lee el estado del driver junto con la cantidad y lo trata como falla:

```
  [FAIL] rx queues: none opened on enp6s0
        'show hardware-interfaces' marks the card pmd-init-fail, so the
        1 of 1 it lists were configured and never opened:
        the driver refused the port and the card carries no
        traffic. 'journalctl -u vpp' has the driver's reason.
```

Esa misma placa aparece como interfaz en estado `error`, algunas líneas más abajo.

**No se pudo leer nada:** la palabra `requested` queda solo para el equipo en el que no se pudo leer nada. El número es lo que se **pidió**, y la línea de abajo dice que es solo eso:

```
  [ ok ] rx queues requested: num-rx-queues 4
         what the dataplane opened could not be read: it is not
         answering, so the count in effect is unknown on this box.
```

En un equipo que no entregó ninguna placa al dataplane, y por eso no pidió nada, la línea lo dice con todas las letras en lugar de salir vacía:

```
  [ ok ] rx queues requested: default (1 per interface, one worker takes all)
         the dataplane holds no card that reports its queues, so
         there is no count in effect to read back.
```

# Próximo paso

[Autotest: ¿el ajuste de arranque está vigente?](/s/wiki-es/doc/autotest-el-ajuste-de-arranque-esta-vigente-o5cfqdPRtM)
