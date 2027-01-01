# Pool dinámico: la capacidad es por worker

Esta página explica por qué un pool dinámico (BPA) puede rechazar a un suscriptor aun con bloques libres, y cómo dimensionar teniendo eso en cuenta.


:::info
**En pocas palabras:** en un pool dinámico, los bloques se reparten entre los **workers** y cada suscriptor solo toma bloques de la porción de su propio worker. Dimensione por la línea de `show cgnat pool` que dice cuántos suscriptores atiende el pool sea cual sea la dirección. El préstamo entre porciones (`rebalance enable`) existe, pero viene desactivado.

:::

# La cuenta es por worker

Un **worker** es un núcleo del procesador dedicado a reenviar paquetes. En un pool dinámico, los bloques se reparten entre los workers del dataplane, y cada suscriptor toma bloques solo de la porción de su propio worker. Cuál es su porción es aritmética sobre la dirección interna, no un contador.

Por eso:

* un suscriptor puede ser rechazado habiendo bloques libres en la porción de al lado;
* la capacidad que el pool puede prometer es menor que el total de bloques.

# Dimensione por la línea correcta

`show cgnat pool` dice ese número cuando es menor que el total: una línea con cuántos suscriptores atiende el pool **sea cual sea su dirección**, y el motivo (los bloques repartidos entre los workers). Dimensione por ella, no por el total.

* La pérdida es **nula** cuando su DHCP entrega direcciones internas en secuencia desde el comienzo del rango.
* La pérdida **pesa** en un pool pequeño con muchos workers.

Para ver cuántos bloques de cada porción están en uso, use `show cgnat blocks`.

# El préstamo entre porciones: `rebalance`

El dataplane sabe prestar un bloque de una porción a otra, pero eso viene **desactivado**. `rebalance enable`, en `nat` > `cgnat`, lo activa. [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) dice cuándo vale la pena.

La demanda que lee el préstamo es la cantidad de suscriptores **distintos** que la porción rechazó en los últimos cinco segundos y que todavía no tienen bloque, y no la cuenta de paquetes rechazados.

Lo que se midió en un banco de pruebas con carga desigual entre tres workers:

| Con `rebalance` activado | Resultado |
|------------------------|-----------|
| porción saturada       | de 13-15% de las sesiones sin atender a 0,4% |
| porciones que prestan  | 7-9% de las sesiones rechazadas al principio (atendidas tras 6-9 segundos, en la mediana) y cerca de 1% sin atender |

Con una carga equilibrada no ayuda y puede empeorar un poco. Por eso sigue desactivado por defecto.

# Cuando la respuesta es capacidad

Si su pool dinámico rechaza con bloques libres y usted prefiere no prestar, o si todas las porciones están llenas, la respuesta es capacidad: más direcciones públicas o un segundo pool, por los caminos de las próximas páginas.

# Próximo paso

[Hacer crecer el pool con interrupción: commit remap](/s/wiki-es/doc/hacer-crecer-el-pool-con-interrupcion-commit-remap-rF5zHGK5gC)
