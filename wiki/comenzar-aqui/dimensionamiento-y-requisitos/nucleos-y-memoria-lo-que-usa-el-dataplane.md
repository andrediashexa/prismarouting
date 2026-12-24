# Núcleos y memoria: lo que usa el dataplane

Cuántos núcleos usa el equipo y qué queda para el plano de control, y cómo calcula la memoria. Esta página forma parte de [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd).

# Cuántos núcleos, y qué queda para el plano de control

El equipo entrega al dataplane **todos los núcleos físicos del procesador que atiende la placa de red, menos el primero**. Esos núcleos quedan aislados: el planificador de Linux no coloca nada más en ellos, y cada uno ejecuta un hilo de reenvío que nunca duerme. El primer núcleo queda para el sistema operativo, el enrutamiento, la VTY, el SSH - y el hilo principal del dataplane.

En un equipo de 4 u 8 núcleos eso está equilibrado. En un procesador de 32 núcleos, no: son 31 núcleos reenviando y **uno** cargando todo lo que no reenvía. Y el hilo principal del dataplane, que está en ese mismo núcleo, necesita detener el reenvío por un instante una vez por segundo para hacer el mantenimiento de las sesiones. Cuanto más trabajo de control compite por ese núcleo, más tiempo espera para ser planificado - y el reenvío espera con él.

| Núcleos del procesador | Reenviando | Para todo lo demás |
|-----------------------:|-----------:|-------------------:|
| 4                      | 3          | 1                  |
| 8                      | 7          | 1                  |
| 32                     | 31         | 1                  |

## Devolver núcleos

`workers <n>`, en `system` > `cpu` en la VTY (a partir de la 0.146.1; antes, solo editando `PRISMA_MAX_WORKERS` en `/etc/prisma-routing/tune.env`), limita cuántos núcleos físicos se convierten en hilos de reenvío. **Viene vacío**, y vacío significa sin límite: exactamente el comportamiento descrito arriba. Al completarlo, los núcleos liberados dejan de estar aislados y vuelven al planificador, donde el enrutamiento y la VTY pueden usarlos de verdad.

Cada núcleo devuelto es esa porción de la capacidad de reenvío. No existe un valor predeterminado porque el intercambio depende de cuánto trabajo de control carga el equipo: un equipo que solo recibe la ruta predeterminada casi no tiene plano de control; uno que recibe dos tablas completas, rehace la política BGP y además atiende consultas tiene bastante.

**Disminuir el número de workers cuesta un arranque; aumentarlo cuesta dos, y el segundo es diferente.** Medido:

| Qué hace usted | Próximo arranque | El arranque siguiente |
|----------------|------------------|-----------------------|
| Baja el límite (menos workers) | ya arranca con menos workers | los núcleos liberados salen del aislamiento y vuelven al planificador |
| Sube el límite, o borra el valor | arranca **en modo conservador**: sin workers, sin hugepages, sin placa de datos | arranca con el plan completo |

El modo conservador del segundo caso no es un defecto: el equipo no puede fijar un worker en un núcleo que el kernel todavía no aisló, y aislar es cosa de la línea de comandos del kernel, que solo vale en el arranque siguiente. Pero es un equipo sin reenvío durante un arranque. **Programe ese cambio para una ventana**, y revise el self-test del primer arranque antes de darlo por terminado.


:::info
**El self-test de arranque indica de qué lado está su equipo.** Imprime cuántos núcleos quedaron para el plano de control y advierte cuando quedó **uno** habiendo más de uno aislado, es decir, cuando había un núcleo para devolver y no se devolvió. Un equipo de dos núcleos no recibe esa advertencia: no tiene nada que devolver.

:::


:::warning
**El plano de control queda anclado a los núcleos que no son del dataplane.** En cada arranque, el equipo ancla el sistema, el enrutamiento, el SSH, la VTY y los contenedores de control a todos los núcleos que el kernel no aisló, y el dataplane se ejecuta en un grupo aparte, con los workers en sus núcleos. Antes esto era solo herencia: medido en un equipo de 4 núcleos con 1 a 3 aislados, el enrutamiento y el SSH podían ejecutarse en cualquiera de los cuatro, y un shell que pidiera el núcleo 3 lo conseguía. Ahora el mismo pedido se rechaza, y `show system cpu` muestra a qué núcleos está anclado el plano de control.

Quien decide cuánta CPU tiene el plano de control es la división de los núcleos por rol, justo abajo, y eso es una decisión de dimensionamiento, no un límite de proceso.

:::

## Núcleos por rol: plano de control, hilo principal y workers

Los núcleos físicos del procesador que atiende la placa se distribuyen en este orden: primero los del **plano de control**, después (si se pide) uno solo para el **hilo principal del dataplane**, y el resto se convierte en **worker**. Esto se configura en la VTY, en `system` > `cpu`:

```
prisma# [edit] system
prisma# [edit system] cpu
prisma# [edit system / cpu] control-plane 2
prisma# [edit system / cpu] main-thread dedicated
prisma# [edit system / cpu] commit
```

| Comando | Qué hace | Predeterminado |
|---------|----------|----------------|
| `control-plane <n>` | cuántos núcleos físicos quedan para el sistema, el enrutamiento, el SSH, la VTY y los contenedores | `1`            |
| `main-thread shared` | el hilo principal del dataplane comparte el primer núcleo del plano de control | sí             |
| `main-thread dedicated` | el hilo principal recibe un núcleo exclusivo, aislado como el de un worker; cuesta un worker | no             |
| `workers <n>` | como máximo `n` workers; los núcleos que sobran quedan para Linux, sin aislarse | un worker por cada núcleo restante |
| `cgnat-workers <n>` | cuántos workers traducen; los demás solo reciben de la placa y entregan al worker dueño del suscriptor | todos hacen ambas cosas |
| `no control-plane`, `no main-thread`, `no workers`, `no cgnat-workers` | vuelve al valor predeterminado |                |

**Por qué darle un núcleo al hilo principal:** una vez por segundo detiene los workers para expirar sesiones, y el reenvío espera mientras no se ejecuta. Si comparte núcleo con el enrutamiento, espera al enrutamiento; con una tabla BGP completa convergiendo, eso se nota. En un núcleo exclusivo, no espera a nadie.

**Workers de RX y workers de CGNAT.** Por defecto, todo worker recibe paquetes de la placa y también traduce. Con `cgnat-workers <n>`, los últimos `n` workers quedan solo con la traducción, y los demás solo reciben y entregan cada paquete al worker dueño de ese suscriptor. Eso cuesta una entrega entre workers por paquete; si compensa depende del tráfico y de la máquina, y es exactamente lo que mide un benchmark comparando las dos formas. Medido en un laboratorio con tres workers y el 0 solo recibiendo: todo paquete entró por el worker 0, la traducción ocurrió solo en los workers 1 y 2, y el pool dinámico quedó dividido entre esos dos.

Pedir tantos workers de CGNAT como tiene el equipo no separa nada: al menos uno debe recibir, y el equipo lo indica en el informe de arranque.

**El worker es lo primero.** En un equipo demasiado pequeño para lo que se pidió, el equipo mantiene al menos un worker, renuncia primero al núcleo dedicado y después a núcleos del plano de control, y lo indica en el informe de arranque con una línea `WARNING`.

El cambio va a `tune.env` (`PRISMA_CONTROL_PLANE_CORES`, `PRISMA_MAIN_THREAD` y `PRISMA_CGNAT_WORKERS`) y **vale en el arranque siguiente**, como todo lo que es aislamiento de núcleos, y con la misma regla de la sección anterior: quitar núcleos del plano de control aísla núcleos que no estaban aislados, y eso pasa por un arranque en modo conservador antes del plan completo. `show system cpu` muestra lado a lado lo que está configurado y lo que está ejecutando este arranque:

```
prisma> show system cpu
configured, in effect from the next reboot:
  control-plane cores   2
  VPP main thread       dedicated
  VPP workers at most   every core left
  CGNAT workers         all, each also receiving
this boot:
  VPP main thread       core 0
  VPP workers           1-3
  translating workers   all of them
  isolated from Linux   1-3
  control plane held to 0
```

`show system tuning advice` indica si el layout que se está ejecutando es el que el equipo debería tener (workers desiguales, colas que no coinciden, hilo principal que sobra o que falta) con la línea de la VTY que lo cambia, y trae una tabla de 4 a 32 vCPU con la división recomendada y los workers que el ajuste del equipo obtiene de cada una. En una VM, también trae la fijación de CPU para el hipervisor: vea [Ejecutar Prisma Routing en una máquina virtual](/s/wiki-es/doc/ejecutar-prisma-routing-en-una-maquina-virtual-et1W8N6fwr).

## Memoria por rol: plano de control, CGNAT y buffers

La RAM del equipo se divide en dos lados. Las **hugepages** son del dataplane: la memoria del CGNAT (sesiones y suscriptores), los buffers de paquetes y un margen. El **resto** es del plano de control: el sistema, el enrutamiento, el SSH, la VTY y los contenedores. Una hugepage nunca se devuelve a nadie, así que lo que el plano de control tiene garantizado es exactamente la RAM que no se convirtió en hugepage.

Los tres números se configuran en la VTY:

```
prisma# [edit] system
prisma# [edit system] memory
prisma# [edit system / memory] control-plane 12
prisma# [edit system / memory] buffers 65536
prisma# [edit system / memory] commit
```

| Comando | Qué hace | Sin él |
|---------|----------|--------|
| `system memory control-plane <GB>` | la RAM que conserva el plano de control, fuera de las hugepages | un cuarto de la RAM, como mínimo 2 GB |
| `system memory buffers <n>` | cuántos buffers de paquetes por nodo NUMA | 16384 por worker |
| `nat cgnat memory <GB>` | la memoria de las sesiones y de los suscriptores del CGNAT | calculada según la meta de suscriptores |

Una tabla BGP completa ocupa unos 840 MB en bgpd y unos 550 MB en zebra, medidos. Un equipo que recibe dos tablas completas y además atiende consultas necesita más que el valor predeterminado en una máquina pequeña. Si la suma pedida supera lo que da la RAM, el arranque limita las hugepages y lo indica en el informe.

Vale en el arranque siguiente, porque las hugepages se reservan en la línea de comandos del kernel. `show system memory` muestra lado a lado lo configurado y lo que tiene este arranque:

```
prisma> show system memory
configured, in effect from the next reboot:
  control plane keeps   12 GB
  CGNAT memory          8 GB
  packet buffers        65536 per NUMA node
this boot:
  RAM                   16.0 GB
  hugepages             4.0 GB
  VPP main heap         2G
  packet buffers        49152 per NUMA node
  statistics segment    VPP default, 32M
  control plane uses    3.0 GB
```

## Qué acepta el archivo de ajuste

`/etc/prisma-routing/tune.env` se lee en cada arranque, y cada uno de sus valores tiene un formato. Un valor fuera de ese formato se **rechaza en voz alta**, con el nombre de la variable y el valor entre comillas, y el equipo usa en su lugar el valor de fábrica.

| Variable | Acepta | De fábrica | Si se rechaza |
|----------|--------|------------|---------------|
| `PRISMA_DATAPLANE_IF` | nombre de interfaz, o vacío | vacío      | —             |
| `PRISMA_SUBSCRIBERS` | solo dígitos | `200000`   | `200000`      |
| `PRISMA_LOW_LATENCY` | `1` o `0`, nada más | `1`        | `1`           |
| `PRISMA_MAX_WORKERS` | solo dígitos, o vacío para sin límite | vacío      | sin límite    |
| `PRISMA_CGNAT_MEMORY_GB` | GB enteros, o vacío para la estimación según `PRISMA_SUBSCRIBERS` | vacío      | la estimación |
| `PRISMA_CONTROL_PLANE_CORES` | solo dígitos, 1 o más, o vacío | vacío (un núcleo) | un núcleo     |
| `PRISMA_MAIN_THREAD` | `shared` o `dedicated`, o vacío | vacío (`shared`) | `shared`      |
| `PRISMA_CGNAT_WORKERS` | solo dígitos, 1 o más, o vacío | vacío (todos) | todos hacen ambas cosas |
| `PRISMA_CONTROL_PLANE_MEMORY_GB` | GB enteros, 1 o más, o vacío | vacío (un cuarto de la RAM) | un cuarto de la RAM |
| `PRISMA_BUFFERS_PER_NUMA` | solo dígitos, o vacío | vacío (16384 por worker) | 16384 por worker |

`PRISMA_LOW_LATENCY=1` desactiva los estados profundos de ahorro de energía del procesador, desactiva las páginas grandes transparentes y mantiene el gobernador de frecuencia en `performance`. Cuesta energía y compra ráfagas predecibles, y por eso viene en `1`: esto es un router. `0` deja los tres en paz, para un equipo que necesita ahorrar más de lo que necesita reenviar.


:::warning
**Escriba exactamente** `**1**` **o** `**0**`**.** Un valor como `true` o `sim` se rechaza: el equipo indica qué variable rechazó, con qué valor, y cuáles son los dos valores que acepta y qué hace cada uno. Sigue con `1` y el arranque continúa.

Esto es deliberado: un error de tipeo **no** puede costar el ajuste del equipo. Una configuración ignorada se arregla editando una línea; un arranque que falla en medio del ajuste deja la línea de comandos del kernel diciendo una cosa y el archivo del dataplane diciendo otra, y entonces el equipo reenvía a medias sin ningún contador que lo muestre.

:::

**¿Cambió** `**tune.env**`**? Solo vale en el arranque siguiente.** El aislamiento de núcleos, las hugepages y los estados de energía son línea de comandos del kernel. Cuando el archivo ya dice una cosa y el equipo todavía ejecuta la línea antigua, el self-test de arranque lo dice con todas las letras, en lugar de dar el equipo por ajustado.

**Y lee lo que hizo el kernel, no lo que se pidió.** Un parámetro se puede perder en tres lugares (`update-grub` no se ejecutó, el equipo no se reinició, o el kernel lo vio y lo rechazó), y el equipo que pidió páginas de 1 GB en un procesador que no tiene páginas de 1 GB pasó toda su vida diciendo que estaba ajustado. Son dieciséis reglas leídas de vuelta de la máquina en funcionamiento, cada una en uno de cuatro estados: **vigente**, **pedido y no vigente**, **no se puede leer en este equipo** y **no se pidió aquí**. Los cuatro están descritos, con las líneas que imprime el equipo, en *Operación y diagnóstico*.

## El self-test verifica los núcleos que recibió el dataplane

El equipo calcula el plan de núcleos en cada arranque y lo graba en un archivo que el dataplane lee al iniciar. Dos cosas pueden salirse de lugar sin ningún síntoma:

* el dataplane puede estar ejecutándose desde **antes** del último cambio de plan, y en ese caso sigue en los núcleos con los que arrancó mientras la pantalla reporta el plan nuevo;
* la línea de comandos del kernel puede no haberlo acompañado, y en ese caso un hilo de reenvío comparte el núcleo con todo lo demás.

En los dos casos el equipo arranca, reenvía, responde a todo y entrega una fracción de la capacidad. **No hay contador que lo delate**: un hilo que nunca duerme marca 100% de uso tenga o no el núcleo para sí solo.

Por eso el self-test no verifica el archivo: verifica dónde colocó realmente el kernel los hilos del dataplane y qué núcleos está aislando realmente el kernel, y reclama cuando los tres no concuerdan. Reiniciar el dataplane resuelve el primer caso; el segundo requiere un `update-grub` y un reboot.

# Cómo calcula el equipo la memoria del dataplane

En cada arranque, `prisma-routing-tune` decide cuántas páginas de 1 GB (hugepages) reserva el kernel para VPP. Es memoria que sale de Linux y queda dedicada al dataplane. Dentro de ella está el **heap principal**, que es la memoria del CGNAT: todas las sesiones, las dos tablas de sesiones y los registros de suscriptores viven allí.

## Darle al CGNAT una memoria propia

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] memory 8
prisma# [edit nat / cgnat] exit
prisma# [edit nat] exit
prisma# [edit] commit
```

El `commit` indica cuántas sesiones admite ese número y que **vale a partir del próximo reboot**: la memoria se reserva mediante la línea de comandos del kernel, y hasta entonces el dataplane tiene la que tenía en el arranque. Ejecute `save` y reinicie en su ventana. `no memory` vuelve a la estimación.

**Cómo elegir el número.** Lo que decide es el número de **sesiones** abiertas al mismo tiempo, no el de suscriptores. Medido: cerca de 300 bytes por sesión con millones de ellas, y menos de 1 KB por suscriptor. 200 mil suscriptores con 100 sesiones cada uno son 20 millones de sesiones, unos **6 GB**. Con 300 sesiones cada uno, unos 17 GB.

`show cgnat memory` muestra el tamaño del heap, cuánto está en uso, cuántas sesiones caben todavía, cuántas se rechazaron por falta de memoria y si el número dado ya está vigente.

## La cuenta

**1. La memoria del CGNAT.** El número que usted dio. Sin él, una estimación: `PRISMA_SUBSCRIBERS` × 13,5 KB, redondeado a GB, como mínimo 1. Con el valor predeterminado de 200000 da **3 GB**, unas 45 sesiones por suscriptor.

**2. Buffers de paquetes.** 1 GB por cada 4 workers, redondeando hacia arriba, como mínimo 1. En una máquina de 8 núcleos, 1 queda para el sistema y 7 se convierten en workers: **2 GB**.

**3. Margen.** **1 GB**, fijo, para el resto de la memoria física de VPP.

**4. Lo deseado** es la suma. Con 8 GB dados: 8 + 2 + 1 = **11 GB**.

**5. El techo según la RAM de la máquina.** Linux, Docker y FRR quedan fuera de las hugepages, con `máx(2, RAM ÷ 4)` GB. La RAM se toma en GB enteros, redondeada hacia abajo: una VM de "16 GB" muestra unos 15,6, que pasan a ser 15. Entonces quedan 3 GB para el sistema, el techo es 12, y el equipo reserva **mín(11, 12) = 11 GB**.

**6. El heap** es lo reservado, menos los buffers, menos el margen: 11 − 2 − 1 = **8 GB**, exactamente lo que se dio. **Ya no hay techo de 2 GB**: ese techo limitaba a cualquier equipo a unos 10 millones de sesiones, fuera cual fuera la RAM.

| RAM de la VM | Memoria del CGNAT pedida | Reservado | Heap del CGNAT | Sesiones, aproximadamente |
|--------------|--------------------------|-----------|----------------|---------------------------|
| 8 GB         | estimación (3 GB)        | 5 GB      | 2 GB           | 6 millones                |
| 16 GB        | 8 GB                     | 11 GB     | 8 GB           | 27 millones               |
| 32 GB        | 16 GB                    | 19 GB     | 16 GB          | 56 millones               |

Cuando el techo recorta lo deseado, el log del ajuste advierte cuántos GB faltaron. Por debajo de 2 GB el equipo no reserva nada y arranca en el perfil conservador, que funciona pero no tiene rendimiento.

**Cuando el heap se llena, el equipo rechaza la sesión nueva y la cuenta**, y el dataplane sigue en pie: las sesiones que ya existen siguen traduciendo.

# Memoria por estructura

| Estructura | Dimensionamiento | Orden de magnitud |
|------------|------------------|-------------------|
| Bitmap de puertos | `block-size` bits por suscriptor activo | 64 bytes con bloques de 512 → \~13 MB para 200 mil suscriptores |
| Sesiones   | un pool y dos tablas por worker | \~300 bytes por sesión, medido con 2 millones de sesiones |
| Propiedad de bloque (modo dinámico) | 4 bytes por bloque, por porción de worker |                   |

La tabla de sesiones se ajusta con:

```
nat
 cgnat
  session-table buckets <n> memory <MB>
  exit
 exit
```

El valor predeterminado es 16 mil buckets. **El número de** `**memory**` **no dimensiona nada:** las tablas, como todas las sesiones, quedan en el heap principal del dataplane, y es ese heap el que se llena.

**Quien decide la memoria es el número de sesiones, no el de suscriptores.** Medido: un suscriptor cuesta menos de 1 KB, y una sesión cerca de 300 bytes cuando son millones. 200 mil suscriptores con 100 sesiones cada uno son 20 millones de sesiones, unos 6 GB.

Cuando el heap se llena, el equipo **rechaza la sesión nueva y la cuenta**, y el dataplane sigue en pie: las sesiones que ya existen siguen traduciendo. El contador aparece como `no memory for a new session`. Antes de esto el dataplane se caía por completo, llevándose a todos los suscriptores con él.

# Ver también

* [Dimensionamiento y requisitos](/s/wiki/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) — la página que reúne este tema
