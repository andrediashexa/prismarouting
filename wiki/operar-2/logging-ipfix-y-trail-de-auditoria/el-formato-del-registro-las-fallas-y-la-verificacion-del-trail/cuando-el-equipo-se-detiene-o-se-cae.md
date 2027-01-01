# Cuando el equipo se detiene o se cae

Esta página explica qué pasa con los registros de conexión cuando el equipo se detiene de forma planificada, cuando el colector está atrasado y cuando el equipo se cae sin aviso, y cómo separa el colector esos casos.


:::info
**En pocas palabras:** en una parada planificada, el equipo cierra cada bloque con un `natEvent 17`. Lo que el colector no logre recibir en el momento va a un archivo de spill y se entrega después. En una caída, no sale nada; el **marcador de reinicio** (IE 160) le permite al colector saber que las asignaciones abiertas terminaron ahí.

:::

# Por qué importa el reinicio

El mismo hueco de la liberación aparece en el reinicio, y por un motivo más común que la inactividad: **todo reboot planificado** dejaría atrás un bloque retenido en el instante de la parada, sin ninguna liberación.

* El **paquete de actualización** no pasa por aquí: cambia los archivos y no reinicia nada. Los bloques del dataplane antiguo se cierran cuando usted lo reinicie, a la hora que elija.
* La **reinstalación por el medio** sí pasa, porque empieza deteniendo el equipo.

# Parada planificada

Una parada ordenada del dataplane (`system dataplane restart`, `system reboot`, `system shutdown`) **libera todos los bloques antes de salir**. Sale un `natEvent 17` por cada bloque todavía retenido, en todo transporte activado, con la marca del **instante de la parada**.

Lo mismo vale para un pool borrado, o cambiado por un cambio de prefijo o de tamaño de bloque: cada bloque que retenía se cierra con un `natEvent 17` en el instante del cambio, antes de que el pool deje de saber de quién era.

El instante es el de la parada, y no uno anterior, a propósito: el equipo no observó el momento en que el bloque dejó de usarse, y un registro que adivinara ese momento sería un registro inventado.

## Cuando el colector está atrasado en el momento de la parada

Las liberaciones se escriben en el instante de la parada, pero el colector puede no estar listo para recibirlas todas de una vez. Dos casos, y el segundo es el común:

* un colector lento, o que dejó de leer sin cerrar la conexión;
* un equipo con **muchos bloques retenidos**. La parada escribe una liberación por bloque, de una sola vez, y eso es más de lo que cabe en el socket en una pasada.

En los dos casos, los bytes que sobraron **no se pierden** mientras haya dónde escribir. Van a un archivo en el disco del propio equipo y vuelven en la próxima conexión con el colector, en el orden en que se escribieron:

* `/var/log/prisma-routing/ipfix-spill.bin` para el IPFIX sobre TCP;
* `/var/log/prisma-routing/syslog-spill.bin` para el syslog.

Son los mismos archivos que cubren un colector caído, y cada uno se detiene en su techo.

Lo que esto cambia para quien opera:

* Después de un reboot, parte de las liberaciones puede llegar al colector **algunos segundos después de que vuelva el equipo**, y no en el instante de la parada. La marca de tiempo de cada registro sigue siendo el instante de la parada, que es lo que responde a una orden judicial.
* Mientras la exportación por TCP no vuelva a conectarse, el archivo queda en el disco.
* El estado de la exportación muestra, por transporte, cuántos bytes fueron al archivo, cuántos ya volvieron y cuántos se descartaron. El descarte solo ocurre cuando no hay dónde escribir o cuando el archivo llegó a su techo, y se cuenta, nunca es silencioso. Un descarte en la propia parada, cuando el contador muere junto con el proceso, se informa en el registro del sistema con cuántos bytes no se pudieron escribir.


:::warning
Un equipo apagado definitivamente deja esos registros en el archivo. **Copie el archivo antes de dar de baja el equipo.**

:::

```
show cgnat logging
```


:::info
Medido con el colector leyendo normalmente y 4001 bloques retenidos: 70 kB de liberaciones todavía estaban en el buffer de salida en el instante en que terminó el proceso, cerca de 1500 registros. Todos llegaron al colector en el reinicio siguiente.

:::

# Corte de energía

Un equipo que pierde energía, que el kernel mata por falta de memoria o que entra en pánico **no emite nada**. No hay nada que hacer al respecto: no existe un instante en el que hubiera podido escribir el registro. Sus asignaciones quedan abiertas.

Por eso la parada ordenada por sí sola **no** resuelve el problema. Cierra los casos que el equipo vio venir, y dejaría a quien lee el log convencido de que toda asignación abierta es una asignación vigente, equivocándose justamente en los equipos que se cayeron.

# El marcador de reinicio

Para separar los dos casos, el equipo anuncia **cuándo empezó esta encarnación del dataplane**, en una segunda plantilla, en el campo `systemInitTimeMilliseconds` (IE 160). La IANA registra ese campo exactamente como *"el instante absoluto de la última (re)inicialización del dispositivo IPFIX"*.

Cuándo sale el anuncio:

* cada 30 segundos, en UDP;
* una vez por arranque, al comienzo del flujo, en TCP y en syslog;
* y una vez más justo después de entregar un spill cuyo techo descartó registros, ya que el anuncio pudo haber estado entre ellos.

Con esto, una asignación sin liberación pasa a tener tres lecturas, y no dos:

| Lo que tiene el colector | Lectura |
|--------------------------|---------|
| asignación y liberación  | el suscriptor tuvo esos puertos entre los dos instantes: respuesta exacta |
| asignación sin liberación, y el valor del marcador **no** cambió después | **todavía vigente**: el suscriptor tiene esos puertos ahora |
| asignación sin liberación, y el marcador anunció un valor **nuevo** después | **terminó en ese reinicio**: el equipo se cayó reteniendo el bloque y no observó el final. La respuesta honesta es la ventana entre el último registro de la encarnación anterior y el nuevo instante de inicio, no un instante |


:::info
El valor del marcador se **fija** (*latched*) al inicio del proceso y no se recalcula. Lo que importa es que **cambie** cuando se sustituye el proceso; un valor recalculado en cada envío saltaría con cada ajuste de reloj y se leería como un reinicio que no hubo.

En cambio, un equipo cuyo reloj todavía estaba mal cuando arrancó el dataplane lleva un valor absoluto equivocado hasta que se reinicie. Sigue siendo diferente del de la encarnación anterior, que es para lo que lo lee el colector.

:::


:::warning
**Un colector que no conoce el IE 160 sigue viendo asignaciones abiertas y no puede distinguirlas.** Esto no es un defecto del equipo: los registros salen, la segunda plantilla se anuncia junto con la primera, y quien decodifica es el colector. Al elegir o configurar un colector para retención legal, confirme que guarde el `systemInitTimeMilliseconds` por exportador y vuelva a procesar las asignaciones abiertas cuando ese valor cambie.

:::

# Cómo saber si salió bien

```
show cgnat logging
```

La línea del marcador aparece en el estado de la exportación, con la plantilla que lo lleva, cuántos salieron ya y el instante de inicio de esta encarnación.

Si el número de marcadores enviados no sale de cero con la exportación activada, el colector no tiene cómo separar los casos anteriores. Trátelo como una exportación rota, no como algo cosmético.

# Próximo paso

[Verificar que el trail no fue adulterado](/s/wiki-es/doc/verificar-que-el-trail-no-fue-adulterado-Zps9Gdd5Kx)
