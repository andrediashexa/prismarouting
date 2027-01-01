# Colas y MTU que el equipo lee de la placa

Esta página explica qué le pregunta el ajuste de arranque a cada placa (cuántas colas tiene y cuál es la MTU máxima) y cómo leer lo que dice el informe de arranque sobre eso.


:::info
**En pocas palabras:** el equipo lee la placa antes de escribir su configuración. Si la placa limita al equipo, el informe de arranque lo dice, en una línea por placa.

:::

# Colas: cuántos workers reciben paquetes

Los **workers** son los núcleos que usa el dataplane para procesar paquetes. Cada cola de la placa entrega paquetes a un worker.

El ajuste de arranque le pregunta **a la placa** cuántas colas tiene, en lugar de deducirlo del procesador. Antes pedía una cola por worker. En una placa virtual, que tiene **una** cola, eso hacía que el dispositivo fuera rechazado: el equipo arrancaba dueño de una placa que no podía iniciar. Hoy el número de colas se corrige a partir de la placa.

**El límite se dice, no se aplica en silencio.** Una cola con siete workers significa un worker recibiendo paquetes. Eso es una fracción de la capacidad que tendría ese procesador. Esconder el recorte cambiaría un equipo que no arranca por un equipo lento sin explicación.

# MTU: con qué tamaño empiezan las interfaces

La **MTU** es el paquete más grande que acepta una interfaz. También se lee de la placa y se **corrige**.

* Desde la 0.152.1 toda interfaz sin `mtu` empieza en **1500**, el valor por defecto del equipo. Antes empezaba en los 9000 del propio VPP, y con eso el `tcp-mss auto` daba 8960 y no reducía nada en un camino de 1500.
* Una placa que no acepta ni siquiera el valor por defecto rechaza el dispositivo: el puerto queda en error y no reenvía nada.
* Por eso, cuando alguna placa reclamada tiene un máximo por debajo de 1500, el equipo hace que las interfaces empiecen en el **menor máximo** entre las placas que reclama.
* El valor vale para todas. En un equipo con una placa de 1400 al lado de una de 9000, la de 9000 también empieza en 1400. `mtu <n>` en el bloque de la interfaz sube ese puerto después.


:::info
**Un equipo instalado antes de la 0.152.1 sigue en 9000.** La actualización escribe `mtu 9000` en toda interfaz de la configuración guardada que no tenía `mtu` y deja el archivo `/etc/prisma-routing/mtu-9000-kept`. Con él, el ajuste de arranque no escribe ningún `default-mtu`, como antes.

:::

# Cómo leer el informe de arranque

**Máquina de ocho núcleos con una placa virtual** `**enp1s0**` **de máximo 1500:**

```
# NIC queues, enp1s0: 1, and this box has 7 worker(s). Capped at 1: only that many workers receive packets, so expect a fraction of the forwarding this CPU could do.
# interfaces start at: 1500, this box's default. 'mtu <n>' under
```

**Placa de máximo 1400:** aparece su línea y el párrafo empieza en el máximo de la placa:

```
# NIC max MTU, enp1s0: 1400, below the box's default of 1500
```

seguida de un párrafo que empieza con `# interfaces start at: 1400` y dice por qué ese valor vale para todas las placas.

**Equipo instalado antes de la 0.152.1:**

```
# interfaces start at: VPP's 9000, kept on a box installed before
```

**Una placa con colas de sobra** recibe una línea corta. Una placa que aguanta el valor por defecto **no** recibe ninguna línea de MTU:

```
# NIC queues, enp1s0: 8, enough for 7 worker(s)
```

**Cuando el equipo no logra leer las colas de la placa**, lo dice:

```
# NIC queues, enp1s0: could not be read, so this asks for 7, one per worker. A card with fewer will refuse the device.
```


:::warning
En ese caso vuelve a pedir una cola por worker, que es el número que fallaba. Un equipo a punto de rechazar su propia placa no puede tener el mismo aspecto que un equipo sano.

:::

Un equipo **sin** placa de dataplane no habla de ninguna cola: contar colas no es un dato sobre una máquina que no tiene placa para contar.

# Ver también

* [VM: MTU y colas de la placa virtual](/s/wiki-es/doc/vm-mtu-y-colas-de-la-placa-virtual-QqeLF0BbzL): cómo activar varias colas en el hipervisor
* Vuelva a [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd)
