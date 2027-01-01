# Pool: dónde quedan los bloques extra (block-stride)

Esta página explica `block-stride`: la distancia entre los bloques que tiene un mismo suscriptor en un pool BPA. Decide si el suscriptor se queda con un rango continuo de puertos o disperso.


:::info
**En pocas palabras:** `0` (por defecto) pone el bloque extra donde haya uno libre; `1` pega los bloques; un número mayor los separa. Solo vale en `mode bpa`. Nunca cuesta tráfico: si no se puede respetar la distancia, el equipo entrega cualquier otro bloque.

:::

# Los valores

| Valor | Qué pasa |
|-------|----------|
| `0` (por defecto) | el bloque extra va adonde el pool tenga uno libre — el comportamiento de siempre |
| `1`   | los bloques quedan **pegados**: el segundo empieza donde termina el primero |
| `n`   | los bloques quedan separados `n × block-size` puertos, en la misma dirección pública |

* **Pegado (**`**1**`**)** deja al suscriptor con un rango continuo de puertos. Es la opción para quien atiende órdenes judiciales e investigaciones: un rango en lugar de varios, y el técnico que revisa un horario no necesita cruzar tres intervalos separados.
* **Separado (**`**n**` **mayor)** dispersa al suscriptor por el rango de puertos de la propia dirección pública. Es la opción para quien quiere que observar un intervalo de puertos desde afuera diga lo mínimo posible sobre un cliente.

Ninguna de las dos es obviamente la correcta; por eso es un ajuste. El valor por defecto es el comportamiento antiguo: una configuración escrita antes de que existiera el `stride` se comporta igual cuando el equipo pasa a correr una versión nueva.

# Solo en `mode bpa`

En un pool determinístico el bloque extra viene de la reserva, que es un conjunto aparte, y la distancia no se le aplica. El `commit` rechaza la combinación, en lugar de guardar un ajuste que nunca tendría efecto. La frase del rechazo está en [Qué rechaza commit, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7).


:::info
**El** `**stride**` **nunca le cuesta tráfico a un cliente.** Si el bloque que indica la distancia ya está con otro suscriptor, o si el suscriptor está al final del rango de puertos de su dirección pública, el equipo entrega **cualquier otro bloque** en lugar de rechazar. El cliente sigue funcionando; lo único que cambia es dónde cayó el bloque.

:::

# Cómo saber si salió bien

`show cgnat blocks` cuenta los dos casos:

```
  stride 1: 412 extensions placed where it says, 7 fell back to the free list
```

Solo ceros en la primera columna, con números en la segunda, quiere decir que la distancia elegida **no cabe** en este equipo.

## Por qué la distancia puede no caber: varios workers

Esto pasa cuando la máquina corre con varios workers. Los bloques se dividen entre ellos, y un suscriptor solo puede recibir bloques de la porción de su propio worker. El equipo avisa en el momento en que se crea el pool y dice qué distancia sirve:

```
warning: block-stride 1 on pool residencial cannot be honoured: blocks are sharded 4 ways and a stride step moves by 2, so every block the stride names belongs to another worker
         the nearest stride that can be: 2
         the setting is applied and extensions fall back to the free list; this is a warning, not a refusal
```

Son **tres** líneas, y el dataplane las escribe completas: la primera pasa de 170 columnas y la última de 100, así que en una consola de 80 es la terminal la que las dobla. Para buscar la frase en la pantalla, busque su comienzo, no una línea que termina donde termina su ventana.

Es una advertencia y no un rechazo, a propósito. El número de workers es un ajuste de arranque, y una configuración rechazada por su causa dejaría el pool **sin levantar** después de un reinicio — lo que tira a todo el mundo, para cumplir una preferencia de orden.

# Ver también

* [Pool: prefix-list, rango de puertos y reserva](/s/wiki-es/doc/pool-prefix-list-rango-de-puertos-y-reserva-T7rbw88II7) — la página que reúne este tema
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — la visión general
