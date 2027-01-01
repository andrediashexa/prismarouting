# CGNAT: préstamo de bloques entre workers (rebalance)

Esta página explica el `rebalance`: cuando un worker se queda sin bloques en un pool BPA, puede tomar prestado de la porción de otro. Léala antes de activarlo: viene desactivado por un motivo medido.


:::info
**En pocas palabras:** active el `rebalance` solo cuando `show cgnat blocks` muestre un worker rechazando suscriptores al lado de otro con bloques libres. Si todas las porciones están llenas, el problema es de capacidad, y el `rebalance` no lo resuelve.

:::

# El problema que resuelve

En un pool BPA, el pool se reparte en **porciones**, una por worker (un núcleo del procesador que reenvía paquetes). Cada worker entrega bloques solo de su porción, y un suscriptor cae siempre en el mismo worker.

Por eso un suscriptor puede ser rechazado mientras la porción de otro worker todavía tiene bloques libres. Con `rebalance enable`, el equipo presta un bloque libre de una porción a otra. Lo hace en el ciclo de un segundo en el que ya expira los bloques ociosos: el suscriptor rechazado es atendido en el intento siguiente, cerca de un segundo después.

# Ejemplo

```
prisma# [edit nat / cgnat] rebalance enable
prisma# [edit nat / cgnat] commit
```

| Comando (en `nat` > `cgnat`) | Qué hace |
|--------------------------|----------|
| `rebalance enable`       | activa el préstamo de bloques entre porciones |
| `rebalance disable`      | lo desactiva; los bloques ya prestados quedan donde están |

# Por qué viene desactivado

Es medición, no cautela. Los números del banco de pruebas:

* **Carga desigual entre tres workers, activado:** la porción llena pasó del 13-15% de las sesiones sin atender al 0,4%. A cambio, el 7-9% de las sesiones de las porciones que prestan fueron rechazadas al principio (atendidas después de 6-9 segundos, en la mediana) y cerca del 1% quedó sin atender.
* **Carga equilibrada, con margen:** prestó bloques en los picos y dejó de 4 a 6 sesiones sin atender en cerca de mil, contra 1 a 2 desactivado.
* **Carga equilibrada, con todas las porciones llenas:** solo cambió de worker la falta, y el equipo atendió entre un 0,7% y un 2,7% menos.

# Cuándo activarlo

Actívelo cuando su pool dinámico rechaza suscriptores mientras `show cgnat blocks` muestra bloques libres en la porción de otro worker. Cuando todas las porciones están llenas, la respuesta es capacidad: vea [Ampliar capacidad sin cortar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX).

# Cómo se comporta en la configuración

Es una configuración como cualquier otra:

* aparece en el `show running-config` mientras está activado;
* el `save` lo graba, y el `rollback` lo deshace;
* el equipo lo vuelve a aplicar después de un reinicio y después de `system dataplane restart`.

# Cómo saber si salió bien

`show cgnat blocks` empieza por el estado. Desactivado, la línea es:

```
rebalance off: a worker serves its subscribers from its own slice only
```

En un equipo con un solo worker, la línea dice `rebalance on, and idle`: no hay otra porción de donde tomar prestado.

# Ver también

* [Configuración de CGNAT](/s/wiki-es/doc/configuracion-de-cgnat-WTgNXqphc5) — la visión general
