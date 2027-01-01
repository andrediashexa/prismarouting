# PPPoE: cola o descarte (shaper y policer)

Esta página explica las dos formas en que el equipo mantiene el download de un suscriptor dentro del plan: ponerlo en una cola (shaper) o descartar el exceso (policer). Léala antes de cambiar el valor predeterminado.


:::info
**En pocas palabras:** el predeterminado es el shaper en el download y el policer en el upload. El shaper da menos retransmisiones y reparte el plan por igual entre conexiones; el policer da menos retardo cuando el suscriptor satura el plan. Cambiarlo reinicia el PPPoE y tira todas las sesiones.

:::

# Cómo funciona el shaper

De forma predeterminada, el **download** de cada sesión pasa por una cola propia en el dataplane. Lo que llega por encima del plan espera en la cola y sale al ritmo del plan, en lugar de descartarse.

* La cola guarda hasta 100 ms del plan (25.000 bytes en un plan de 2 Mbit/s, 250.000 en uno de 20 Mbit/s).
* Para que un download TCP no la mantenga llena, el equipo descarta un paquete de vez en cuando mientras la espera supera los 15 ms. Este mecanismo se llama **CoDel**.
* El **upload** sigue con policer: lo que excede el plan se descarta.

# Lo que se midió

En un plan de 20 Mbit/s, el shaper contra el policer:

| Situación | shaper | policer |
|-----------|--------|---------|
| Una conexión TCP | 19,3 Mbit/s, 17 retransmisiones | 19,7 Mbit/s, 823 retransmisiones |
| Ping durante esa conexión | 25 ms  | 12 ms   |
| Cuatro conexiones repartiendo el plan | por igual (Jain 0,994) | desigual (Jain 0,832) |
| UDP a 40 Mbit/s | llega el plan, 19,6 | llega el plan, 20,3 |
| Ping durante ese UDP | hasta 104 ms: la cola llena | 12 ms   |

El índice de Jain mide qué tan justo es el reparto: 1 es todo igual.

Dos cosas para leerlo bien:

* El shaper mide el plan en bytes IP, sin los encabezados PPPoE y Ethernet. Por eso una prueba de velocidad TCP lee un poco por debajo de 20 (el máximo es 19,47).
* Un suscriptor que envía UDP por encima del plan sin parar espera, en su propio tráfico, hasta el tamaño de la cola. El tráfico de los demás suscriptores no se ve afectado.

# Cambiar la forma

Para volver al policer en el download:

```
prisma# [edit pppoe] rate-limit download policer
```

| Comando | Qué hace |
|---------|----------|
| `rate-limit download policer` | Download por descarte. |
| `rate-limit download shaper` | Download por cola (el predeterminado). |
| `rate-limit upload shaper` o `policer` | Lo mismo para el upload (policer es el predeterminado). |
| `no rate-limit download` | Vuelve al predeterminado. |


:::warning
El cambio, en cualquier sentido, reinicia el plano de control PPPoE: **todas las sesiones caen** y vuelven a marcar, ya con la nueva elección.

:::

**Al actualizar un equipo que ya tiene PPPoE**, los archivos del plano de control se reescriben en la próxima carga de la configuración. En ese momento las sesiones vuelven a marcar, una vez, y el download pasa al shaper.

# Cómo saber si salió bien

* `show pppoe summary` indica qué aplica cada sentido.
* `show pppoe session <id>` muestra, para cada sentido con shaper, la cola ahora, los paquetes que pasaron directo y los que esperaron, la espera (promedio y máximo) y los descartes.
* Un NMS sigue las colas por SNMP, en `prBngShaper`: qué aplica cada sentido, las colas ahora y los paquetes que pasaron, esperaron y fueron descartados, sumados en todo el equipo (vea [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z)).

# Ver también

* [PPPoE: límite de banda, IPv6 y CoA](/s/wiki-es/doc/pppoe-limite-de-banda-ipv6-y-coa-FrZB6QdGWk) — la página que reúne este tema
