# Lo que mueve cada cambio

Esta página lista, ajuste por ajuste, qué pasa con los suscriptores de un pool cuando usted cambia su configuración. Consúltela antes de cualquier cambio en producción.


:::info
**En pocas palabras:** prefijos, `block-size`, `ports`, `policy`, `mode`, listas de prefijos, `reserve`, `vrf` y `outside-vrf` **reconstruyen el pool** y terminan sus sesiones. Timeouts, ALGs, `filter`, límites, forwards y similares se aplican en el lugar, sin tirar a nadie.

:::

# Cambios que remapean o reconstruyen el pool

| Cambio | Qué se mueve |
|--------|--------------|
| agregar o quitar un prefijo público | el divisor cambia: **todos** los suscriptores |
| cambiar `block-size` | cambian los bloques por dirección: casi todos. Solo quedan quietos aquellos cuyo bloque empieza en el mismo puerto |
| cambiar `ports` | igual que el tamaño de bloque |
| cambiar `policy` | `interleaved` y `blocked` dividen el índice de formas diferentes: **todos** |
| cambiar `mode` | `deterministic` y `bpa` no son el mismo mapeo (vea la advertencia abajo) |
| agregar o quitar un prefijo **inside** | cambia el índice de toda dirección posterior a él |
| cambiar la `prefix-list-inside` o la `prefix-list-outside` del pool, o una entrada de la lista que usa | lo mismo que escribir los prefijos (vea abajo) |
| cambiar `reserve` | cambia la capacidad que la fórmula puede usar (vea abajo) |
| cambiar `vrf` u `outside-vrf` | **ningún suscriptor se mueve**, y aun así toda sesión del pool termina |

Detalles que importan:

* `**mode**` es el único cambio de mapeo que el `commit` **no** rechaza. La cuenta solo se hace cuando el pool vigente y el nuevo son ambos determinísticos, así que cambiar el modo se aplica sin la advertencia de `commit remap`.
* **Listas de prefijos:** lo que cuenta es el conjunto de direcciones que la lista resuelve. Si cambia, el pool se reconstruye, y en un pool determinístico el `commit` hace la cuenta y pide `commit remap`. `show configuration compare` muestra, debajo de cada pool afectado, los conjuntos nuevos.
* `**reserve**`**:** con `interleaved`, **nadie se mueve**: solo pierden el bloque los suscriptores por encima de la nueva capacidad. Con `blocked`, el divisor es la cantidad de bloques, y casi todos se mueven. En los dos casos es un cambio de capacidad y pide `commit remap`.
* `**vrf**` **y** `**outside-vrf**`**:** la aritmética no cambia, así que el `commit` no pide `commit remap`, pero el pool se reconstruye.

# Cambios aplicados en el lugar

Timeouts, ALGs, `filter`, `max-blocks`, `initial-allocation`, `block-stride`, `tcp-mss`, límites por suscriptor, `utilisation-alarm`, forwards y bypass: **nada** se mueve. Son ajustes que se aplican en el lugar, en un pool que lleva tráfico.

# En un pool dinámico no existe el rechazo


:::warning
**En un pool dinámico (**`**mode bpa**`**) el** `**commit**` **no avisa.** La cuenta de quién se mueve solo tiene sentido donde el bloque es una fórmula. En un pool `mode bpa`, cambiar prefijo, tamaño de bloque, rango de puertos, política, VRF o modo reconstruye el pool de la misma manera: toda sesión suya termina en el instante del `commit`. Pero el `commit` pasa sin pedir `commit remap` y sin imprimir cuenta alguna.

:::

Los bloques que el pool retenía se liberan con un `natEvent 17` cada uno, sellado en el instante del cambio, así que el log sigue cerrado. Trate el cambio como la interrupción que es:


1. programe una ventana y avise;
2. aplique;
3. ejecute `show cgnat blocks` para ver los bloques volviendo a asignarse.

# Próximo paso

[Medir antes: commit check](/s/wiki-es/doc/medir-antes-commit-check-eZxxMTaiA9)
