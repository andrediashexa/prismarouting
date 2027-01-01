# Cuando se llena el bloque de un suscriptor

Esta página ayuda al NOC cuando un solo suscriptor deja de navegar, el equipo está sano y los vecinos no sienten nada. Muestra cómo confirmar que su bloque se llenó, qué hacer y cómo impedir que un host infectado consuma el pool entero.


:::info
**En pocas palabras:** cada suscriptor recibe un **bloque de puertos** (un rango de puertos en una dirección pública, solo para él). Si el bloque se llena, se descarta y el log registra `natEvent 12`. `show cgnat subscriber <ip>` dice cuál de los tres motivos causó el rechazo, y cada motivo pide una acción diferente.

:::

# El síntoma

De forma predeterminada, un suscriptor que llena el bloque **es descartado**, y el log registra `natEvent 12`. Eso es correcto, pero es malo para la atención al cliente:

* el cliente se queda sin internet;
* el equipo no reporta nada anormal;
* el operador no tiene adónde apuntar cuando el cliente llama.

Muchas veces el culpable no es el cliente. Un host infectado abre miles de sesiones y agota su **propio** bloque. Los vecinos que comparten la misma dirección pública no se ven afectados: para eso existe un bloque por suscriptor. Por eso mismo el CGNAT carga con la culpa de una infección que está del otro lado de la red de acceso.

# Descubrir si es eso


1. Consulte al suscriptor por su dirección privada:

   ```
   show cgnat subscriber 100.64.3.19
   ```
2. Busque la línea de rechazos en la respuesta:

   ```
   sessions 4   refusals: ports 0, session cap 6, rate cap 0
   ```

   Encima de ella vienen los bloques que tiene: dirección pública, rango de puertos y cuántos están en uso. Un bloque de extensión viene marcado como tal. Cada contador de rechazo distinto de cero recibe, debajo, una línea que explica lo que significa.
3. Vea qué contador subió. Son **tres contadores separados, y cada uno lleva a una acción diferente**:

| Contador | Qué significa | Qué hacer |
|----------|---------------|-----------|
| `ports`  | el bloque del suscriptor está lleno para ese protocolo | venda más puertos, o aumente `max-blocks` (en un pool determinístico, eso requiere `reserve`) |
| `session cap` | está en el límite configurado | el límite está funcionando, o es demasiado bajo para ese cliente |
| `rate cap` | abre sesiones más rápido de lo permitido | normalmente es una infección, no el cliente |


:::info
Un solo contador para los tres no respondería nada. La separación es la diferencia entre saber que "algo fue rechazado" y saber si usted vende más puertos, ajusta un límite o llama al cliente para avisarle de una infección.

:::

## El caso que los contadores no muestran (pool BPA)

En un pool **BPA** (asignación dinámica de bloques: el bloque se entrega cuando aparece el suscriptor) hay un caso que ninguno de los tres contadores muestra. Es el suscriptor que todavía **no tiene bloque** y es rechazado porque se agotó la porción de su **worker**. El worker es el núcleo del procesador que trata los paquetes de ese suscriptor. Esto puede pasar aun con bloques libres en la porción de otro worker.

Para ese suscriptor, `show cgnat subscriber` muestra en la primera línea cuál es su worker. Debajo, en lugar de la línea de rechazos, dice que no tiene estado vivo: ningún bloque, ninguna sesión. `show cgnat blocks` muestra cuántos bloques de cada porción están en uso. Lo que el pool garantiza sea cual sea la dirección, y qué hacer en este caso, está en [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX).

## Encontrar quién está cerca del límite antes de que alguien llame

```
show cgnat top
```

Lista los suscriptores más cargados, con los puertos en uso de cada uno, por ejemplo `3/512`. El número es el del protocolo más lleno, porque TCP y UDP tienen, cada uno, todos los puertos del bloque. Las columnas `tcp` y `udp` muestran los dos.

# Qué hacer después: las páginas de este tema

| Página | Qué responde |
|--------|--------------|
| [Cuántos están cerca del límite: el histograma y la alarma](/s/wiki-es/doc/cuantos-estan-cerca-del-limite-el-histograma-y-la-alarma-btVtXUrU9d) | ¿Es un cliente infectado o el pool está mal dimensionado? ¿Cómo recibir aviso antes del agotamiento? |
| [Bloques extendidos y la reserva](/s/wiki-es/doc/bloques-extendidos-y-la-reserva-sxM8TBaNfe) | Cómo dar un segundo bloque a quien llenó el suyo, y por qué el pool determinístico necesita `reserve` |
| [Empezar pequeño y hacer crecer solo a quien lo necesita](/s/wiki-es/doc/empezar-pequeno-y-hacer-crecer-solo-a-quien-lo-necesita-iwNsOwMBWf) | Cómo combinar `block-size`, `max-blocks` e `initial-allocation` para atender perfiles diferentes |
| [Dónde caen los bloques extra](/s/wiki-es/doc/donde-caen-los-bloques-extra-5hackaBxRy) | Emparejamiento de dirección y `block-stride` |
| [Límites por suscriptor](/s/wiki-es/doc/limites-por-suscriptor-z1s3T1NARV) | `max-sessions` y `max-session-rate`, y lo que no rechazan |

# Cómo saber si salió bien

```
show cgnat subscriber <ip del suscriptor>
show cgnat top
```


:::success
Los tres rechazos en cero y el suscriptor lejos del total del bloque: el problema no está aquí. Si `rate cap` sube solo, usted encontró una infección antes de que el cliente llame.

:::

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) - `max-blocks`, `reserve`, `initial-allocation`, `block-stride`, `max-sessions` y `max-session-rate`
* [Monitoreo y SNMP](/s/wiki-es/doc/monitoreo-y-snmp-zQ9bTfrh8z) — los suscriptores cerca del límite y los rechazos, vistos desde la NMS
* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — elegir `block-size` para que esto sea raro
* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX) — cuando el pool entero, y no un suscriptor, está en el límite
