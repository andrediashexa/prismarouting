# Reiniciar el dataplane y leer el show version

Esta página explica el último paso de una actualización por el paquete: reiniciar el dataplane para que pase a ejecutar la versión nueva, y cómo saber por el `show version` si eso ya ocurrió.


:::info
**En pocas palabras:** el paquete cambia el dataplane en disco, pero el equipo sigue reenviando con el antiguo hasta el reinicio. Compare la línea `plugin` del `show version` con la primera línea. Cuando quiera, `save` y `system dataplane restart`. Eso tira todas las sesiones.

:::

# El dataplane antiguo sigue en ejecución

El paquete cambia el dataplane **en disco** y no reinicia nada. Hasta el próximo reinicio del dataplane, el equipo sigue traduciendo con el dataplane antiguo, que ya estaba cargado en memoria.

Este es el paso que cuesta algo, y la hora la elige usted.

# Cómo leer el `show version`

Quien cuenta esta historia es la línea `plugin`, y **no** la línea `dataplane`. La pantalla tiene, en este orden:

| Línea | Qué muestra |
|-------|-------------|
| la primera | la versión de Prisma Routing instalada |
| `dataplane:` | la versión del propio VPP (el motor del dataplane); no cambia en un cambio de versión de Prisma Routing |
| `plugin:` | el build con el que se cargó el dataplane en el último arranque; es este el que queda atrás |
| `routing:` | la versión de FRR |
| `daemons:` | los daemons de enrutamiento que están en ejecución |

Compare la línea `plugin` con el número de la **primera** línea:

* cuando las dos no coinciden, el equipo lo dice en voz alta, con un párrafo debajo de la línea `plugin` que explica que solo un reinicio del dataplane las iguala;
* cuando coinciden, no dice nada, que es el estado normal.

La línea `plugin` responde de cuatro formas, y tres de ellas no son divergencia: que el build es tal, que el dataplane no está respondiendo, que el dataplane respondió y no informa ningún build, o que no hay con qué comparar.

Mientras la línea `plugin` esté detrás de la primera, el equipo está ejecutando un producto nuevo con un dataplane antiguo. Es un estado válido y previsto, pero no es donde el equipo debe pasar la semana.

# Reiniciar el dataplane


:::warning
**Reiniciar el dataplane tira todas las sesiones y todos los bloques de puertos.** Cada suscriptor detrás del equipo vuelve a traducirse desde cero. Es rápido, pero no es gratis, y por eso el paquete no lo hace por su cuenta.

Un reboot del equipo hace lo mismo. En los dos casos la detención es ordenada: antes de salir, el dataplane cierra en el log cada bloque que tenía.

:::


1. A la hora elegida, guarde y reinicie desde la propia VTY:

   ```
   prisma> save
   prisma> system dataplane restart
   ```
2. El comando dice lo que cuesta antes de actuar y luego actúa, sin preguntar. Vuelve a ejecutar el ajuste de tuning, levanta el dataplane con las imágenes y el plugin de la versión nueva y reaplica la configuración **guardada** cuando vuelve. Por eso el `save` antes.
3. Cuando termina, `show interface` dice cuándo volvió a reenviar el equipo.

El final del propio `upgrade` lista las mismas opciones, con el costo de cada una.

# Cómo saber si salió bien

* `show version`: la línea `plugin` coincide con la primera, y el párrafo de divergencia desapareció.
* `show running-config` trae lo que ya estaba vigente.
* Un suscriptor real navega, y `show cgnat subscriber` con su IP responde con la dirección pública y el rango de puertos.

# Ver también

* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — la visión general
* [Cuando el equipo se detiene o se cae](/s/wiki-es/doc/cuando-el-equipo-se-detiene-o-se-cae-XnrtgVkyem) — qué pasa con los registros en una detención ordenada
