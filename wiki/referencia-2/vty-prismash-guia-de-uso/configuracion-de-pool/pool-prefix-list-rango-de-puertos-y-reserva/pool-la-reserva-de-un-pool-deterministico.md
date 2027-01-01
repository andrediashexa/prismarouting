# Pool: la reserva de un pool determinístico

Esta página explica `reserve`: los únicos bloques extra que un pool determinístico tiene para dar a quien llene el suyo. Léala antes de elegir el número, porque reduce la capacidad del pool.


:::info
**En pocas palabras:** en un pool determinístico la fórmula entrega todos los bloques, y a quien llena el suyo se le corta. `reserve <n>` guarda `n` bloques de cada dirección pública fuera de la fórmula para usarlos como extra. El precio es atender a menos suscriptores.

:::

# El problema

En un pool `mode deterministic` **no sobran bloques**: la fórmula entrega todos los bloques a algún suscriptor. A quien llena su bloque se le corta — el internet del cliente se detiene, con el equipo sano. Cualquier bloque entregado como extra sería el bloque de otra persona, y su mapeo se rompería en silencio.

`reserve <n>` guarda **n bloques de cada dirección pública** fuera de la fórmula. Esos, y solo esos, son los bloques que un pool determinístico tiene para dar.

# Ejemplo

```
reserve 1
```

La cuenta cambia también, y ese es el precio:

```
bloques por dirección     = puertos por dirección / block-size
bloques que usa la fórmula = bloques por dirección - reserve
capacidad                 = direcciones públicas x bloques que usa la fórmula
```

`show cgnat pool` muestra las dos cuentas lado a lado, y la capacidad ya viene descontada:

```
  reserve      1 block(s) per public IP -> 3 mapped, 1 held for extensions
  capacity     3 subscribers (usable 3)
```

`reserve` es un campo de mapeo: cambiar o quitar la reserva reconstruye el pool y remapea suscriptores.

# Lo que se registra

Cada bloque entregado de la reserva se convierte en **un registro propio** en el log de bloques, y su devolución también. Es lo único que el modo determinístico registra por suscriptor, y tiene que ser así: es el único bloque que la fórmula no produce, así que la configuración con fecha no responde por él sola.

# Cómo hacer el seguimiento

`show cgnat blocks` muestra la reserva y cuenta los rechazos:

```
  reserve exhausted 3 time(s): a subscriber filled its block, was under
  max-blocks 2, and the reserve had nothing left
```

Ese conteo está **separado** del caso de un suscriptor que llega al `max-blocks`, porque la acción es otra:

| Qué pasó | Qué hacer |
|----------|-----------|
| la reserva se agotó (`reserve exhausted`) | aumentar la reserva o agregar direcciones públicas |
| el suscriptor llegó al `max-blocks` | aumentar el límite por suscriptor |

# Tres cosas antes de elegir el número

* **Una reserva menor que el número de workers deja workers sin nada.** El equipo avisa al crear el pool y crea el pool de todos modos. Rechazarlo haría que un pool aceptado hoy no levante después de que la máquina gane workers, y eso tira a todo el mundo.
* **El equipo prefiere un bloque de la propia dirección pública del suscriptor**, para que quien está del otro lado siga viendo un solo host. Es una preferencia, no una garantía: si no hay uno libre en la porción de ese worker, entrega otro en lugar de rechazar.
* `**reserve**` **no vale en** `**mode bpa**` y allí se rechaza. Un pool dinámico ya tiene bloques de sobra — la lista de libres es justamente de donde sale el bloque extra —, así que una reserva quitaría bloques de la misma lista de donde vienen.

# Próximo paso

* [Pool: dónde quedan los bloques extra (`block-stride`)](/s/wiki-es/doc/pool-donde-quedan-los-bloques-extra-block-stride-IW0rMgVRqZ)
