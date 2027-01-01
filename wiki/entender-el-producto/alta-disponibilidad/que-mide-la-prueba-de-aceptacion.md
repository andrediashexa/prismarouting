# Qué mide la prueba de aceptación

Esta página muestra qué se probó en el par activo/standby, cuánto tardó la conmutación y qué quedó fuera de la prueba. Sirve para quien necesita justificar el diseño.


:::info
**En pocas palabras:** se probaron las tres formas de perder el equipo activo y el servicio vuelve en unos 3 a 4 segundos, en la misma dirección pública y en el mismo bloque. **Las conexiones en curso se caen.**

:::

# Cómo se hizo la prueba

La verificación de aceptación se escribió **antes** de la implementación, para que la implementación se juzgara contra el requisito, y no al revés. Pasan todas sus 22 comprobaciones.

| Qué se midió | Resultado |
|--------------|-----------|
| El tráfico traducido del suscriptor a través de la dirección de servicio, antes de cualquier falla | Funciona, y el lado de afuera ve la dirección y el bloque que da la fórmula |
| **Uplink desconectado**, con el equipo vivo y reteniendo la dirección del suscriptor | Sobrevive: el `track` baja la prioridad y el compañero asume, en la misma dirección pública y en un puerto del mismo bloque |
| **Dataplane detenido** de la forma en que el propio servicio se detiene | Sobrevive, en torno a cuatro segundos |
| **Dataplane muerto** con SIGKILL | Sobrevive, en torno a tres segundos |
| Una conexión TCP en curso durante la conmutación | **Se cae**, y una nueva del mismo suscriptor toma la misma dirección y el mismo bloque |

Con un pool NAT64 y un suscriptor solo IPv6, se midieron las mismas tres fallas. El servicio vuelve en unos 3 a 4 segundos, en la misma dirección pública y en el mismo bloque, y las conexiones en curso se caen de la misma forma.


:::warning
La última línea de la tabla es la promesa del par dicha al revés: nadie debe leer una ejecución en verde como "las conexiones sobrevivieron".

:::

# Lo que no se midió

Si la placa de red real avisa que se desconectó el cable. La interfaz de laboratorio no avisa, así que el laboratorio baja el puerto también en el dataplane. Ese es el estado que reporta en hardware una placa con el cable desconectado.

# Próximo paso

* [Verificar si los dos equipos concuerdan](/s/wiki-es/doc/verificar-si-los-dos-equipos-concuerdan-cdde8KIZzk)
