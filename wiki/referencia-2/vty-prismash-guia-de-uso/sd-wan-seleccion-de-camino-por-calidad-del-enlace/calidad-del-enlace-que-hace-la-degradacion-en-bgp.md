# Calidad del enlace: qué hace la degradación en BGP

Esta página explica qué cambia en el enrutamiento cuando un camino se degrada, y por qué un router de otro fabricante en el otro extremo puede necesitar una línea de política.


:::info
**En pocas palabras:** las rutas aprendidas por el camino degradado reciben un `local-preference` menor que 100; las anunciadas por él reciben el AS repetido y la comunidad `65535:0`. Así los dos lados prefieren otro camino, si lo hay.

:::

`**local-preference**` es el número que usa BGP para elegir la salida: gana el mayor, y el valor por defecto es 100. **Prepend** es repetir el propio AS en el anuncio para que el camino parezca más largo.

# Los caminos degradados quedan en orden

Del menos malo al peor:

|     | Rutas aprendidas por el camino | Rutas anunciadas por el camino |
|-----|--------------------------------|--------------------------------|
| el menos malo | `local-preference 99`          | el AS del equipo repetido una vez, comunidad `65535:0` |
| el siguiente | 98                             | dos veces, `65535:0`           |

* Todo queda por debajo del 100 por defecto: un camino bueno le gana a uno degradado, y entre dos degradados gana el menos malo.
* **Con todos los caminos malos, el tráfico queda en el mejor de ellos.**
* Dos degradados solo cambian de lugar cuando el segundo está mejor que el primero por más que la histéresis, durante el tiempo de espera.

# La comunidad `65535:0` y el otro extremo

`65535:0` es la comunidad GRACEFUL_SHUTDOWN (RFC 8326), la que pide "prefiera otra ruta a esta".

| En el otro extremo | Qué pasa |
|--------------------|----------|
| un equipo Prisma, o cualquier FRR | baja la ruta a `local-preference 0` por sí solo |
| otro fabricante    | hace lo mismo con una línea de política |
| un router que ignora la comunidad | igual ve el AS path más largo |


:::warning
**Un router de otro fabricante que ignore las dos cosas puede devolver el tráfico por el camino malo**: cada extremo elige el camino por el que envía.

:::

# Dos límites que usted debe conocer

* **En un hub que acepta las sucursales por un rango de escucha**, la degradación vale solo para lo que aprende el hub: BGP no tiene cómo cambiar lo que se anuncia a un solo vecino de un rango. La propia sucursal mide el mismo camino y corrige lo que el hub envía de vuelta. La pantalla lo indica debajo del camino.
* **La degradación no es configuración.** Se hace con route-maps que crea el equipo y que se ven en el enrutamiento (`show bgp`), pero `show running-config` y `save` nunca las muestran, y un `commit` en medio de una degradación no la deshace.

# Próximo paso

[Calidad del enlace: ver, medir el tiempo y verificar](/s/wiki-es/doc/calidad-del-enlace-ver-medir-el-tiempo-y-verificar-2PQx1eCsGF)
