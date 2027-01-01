# Forward en pool dinámico: el bloque fijado

Esta página explica lo que pasa cuando usted configura un forward en un pool dinámico: el bloque del suscriptor queda fijado a él, y eso tiene un costo y un registro propios.


:::info
**En pocas palabras:** en un pool dinámico, el forward **fija el bloque** del suscriptor: no se devuelve por inactividad ni se entrega a nadie mientras exista el forward. El comando es el mismo que en los demás pools. `show cgnat blocks` muestra cuántos bloques están fijados.

:::

# Por qué el bloque queda fijado

En un pool dinámico, el bloque se entrega en el primer flujo y se devuelve después de que el suscriptor queda inactivo. Un puerto fijado dentro de él seguiría al bloque hacia el siguiente suscriptor. El forward seguiría funcionando y pasaría a alcanzar a **otro cliente**, lo que es peor que no funcionar, porque nada parece roto.

Por eso lo que queda fijado no es el puerto, es el **bloque**. Configurar un forward en un pool dinámico fija el bloque de ese suscriptor. Un bloque fijado **no se devuelve por inactividad ni se entrega a nadie más** mientras exista el forward. Usted sigue indicando solo el puerto público.


:::info
Fijar es permanente por definición, y ese es el costo: ese bloque sale de la rotación del pool. `show cgnat blocks` cuenta los bloques fijados aparte de los bloques en uso, para que usted sepa cuánto del pool no va a devolver ninguna inactividad.

:::

# Tres rechazos que usted va a encontrar

| Rechazo | Qué hacer |
|---------|-----------|
| el bloque está **con otro suscriptor ahora** (el rechazo nombra a quién) | espere a que ese cliente quede inactivo, o atienda a este por otro puerto o pool. Tomar el bloque cerraría sus sesiones vivas |
| el suscriptor está **más allá del número de bloques del pool** | un pool dinámico está sobrevendido a propósito; para ese suscriptor no existe bloque. Amplíe el conjunto público o atiéndalo con un pool que lo alcance |
| el puerto está **fuera del bloque** de ese suscriptor | la misma regla que en los pools determinísticos: consulte el bloque antes de elegir el puerto |

El rechazo por bloque ocupado aparece ya en el `commit check`, antes de cualquier cambio en el equipo.

# Después de un reinicio

El bloque vuelve fijado, sin que usted haga nada. Qué bloque está fijado no es un estado guardado aparte: se deduce del propio forward en la configuración. Basta con que la configuración vuelva, y no existe un segundo lugar que pueda quedar desactualizado.

# En el log

Fijar un bloque se registra como **asignación** y liberarlo como **liberación**, exactamente como cualquier otro bloque (RFC 8158). El evento es del bloque, no del forward:

* un segundo forward dentro de un bloque ya fijado no genera otro registro;
* la liberación solo sale cuando se elimina el último forward del bloque **y** el bloque vuelve de hecho al pool;
* si el suscriptor todavía tiene sesiones en él, el bloque se convierte en un bloque dinámico común y sale después, por inactividad, con su liberación.

En modo dinámico, el log es el único registro de quién retuvo un bloque. Un bloque retenido durante un año sin registro es un mapeo que nadie puede atribuir a un suscriptor después, y aquí eso es una obligación legal.

No hay un registro separado para el "fijar": el trail de configuración ya anota cada `forward` agregado o eliminado, con el operador que lo hizo, y el bloque fijado se deduce de él.

Una configuración se aplica con los pools primero y la exportación después, que es el orden de todo arranque. Por eso, cuando se activa la exportación, el equipo **vuelve a anunciar como asignación** todos los bloques fijados en ese instante. Sin eso, el equipo recién reiniciado retendría cada uno de ellos sin ningún registro.

# Cómo saber si salió bien

```
show cgnat blocks                    cuántos bloques están fijados
show cgnat subscriber 100.64.0.5     dice que el bloque está fijado por un forward
```

# Ver también

* [Reenvío de puertos (port forward)](/s/wiki-es/doc/reenvio-de-puertos-port-forward-Px7qrbVWaq) — la visión general
* [Logging IPFIX y trail de auditoría](/s/wiki-es/doc/logging-ipfix-y-trail-de-auditoria-LHGHuvEHJy) — el registro de asignación y liberación
