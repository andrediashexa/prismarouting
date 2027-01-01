# Memoria del CGNAT: cómo la calcula el equipo

Esta página explica cuánta memoria recibe el CGNAT, cómo elegir ese número y la cuenta que hace el equipo en cada arranque para reservar las hugepages.


:::info
**En pocas palabras:** lo que decide la memoria es el número de sesiones abiertas al mismo tiempo, no el de suscriptores. Cerca de 300 bytes por sesión: 20 millones de sesiones piden unos 6 GB.

:::

# Dónde está la memoria del CGNAT

En cada arranque, `prisma-routing-tune` decide cuántas páginas de 1 GB (hugepages) reserva el kernel para el VPP (el motor del dataplane). Es memoria que sale de Linux y queda dedicada al dataplane.

Dentro de ella está el **heap principal**, que es la memoria del CGNAT: todas las sesiones, las dos tablas de sesiones y los registros de suscriptores viven ahí.

# Darle al CGNAT su propia memoria

```
prisma> configure
prisma# [edit] nat
prisma# [edit nat] cgnat
prisma# [edit nat / cgnat] memory 8
prisma# [edit nat / cgnat] exit
prisma# [edit nat] exit
prisma# [edit] commit
```

El `commit` dice cuántas sesiones admite ese número y que **vale a partir del próximo reboot**: la memoria se reserva en la línea de comandos del kernel, y hasta entonces el dataplane tiene la que tenía en el arranque. Haga `save` y reinicie en su ventana. `no memory` vuelve a la estimación.

## Cómo elegir el número

Lo que decide es el número de **sesiones** abiertas al mismo tiempo, no el de suscriptores. Medido: cerca de 300 bytes por sesión con millones de ellas, y menos de 1 KB por suscriptor.

* 200 mil suscriptores con 100 sesiones cada uno son 20 millones de sesiones: unos **6 GB**.
* Con 300 sesiones cada uno: unos 17 GB.

`show cgnat memory` muestra el tamaño del heap, cuánto está en uso, cuántas sesiones caben todavía, cuántas se rechazaron por falta de memoria y si el número indicado ya está vigente.

# La cuenta de las hugepages


1. **La memoria del CGNAT.** El número que usted indicó. Sin él, una estimación: `PRISMA_SUBSCRIBERS` × 13,5 KB, redondeado a GB, como mínimo 1. Con el valor por defecto de 200000 da **3 GB**, unas 45 sesiones por suscriptor.
2. **Buffers de paquetes.** 1 GB por cada 4 workers, redondeando hacia arriba, como mínimo 1. En una máquina de 8 núcleos, 1 queda para el sistema y 7 se vuelven workers: **2 GB**.
3. **Margen.** **1 GB**, fijo, para el resto de la memoria física del VPP.
4. **Lo deseado** es la suma. Con 8 GB indicados: 8 + 2 + 1 = **11 GB**.
5. **El techo según la RAM de la máquina.** Linux, Docker y FRR quedan fuera de las hugepages, con `máx(2, RAM ÷ 4)` GB. La RAM entra en GB enteros, redondeada hacia abajo: una VM de "16 GB" muestra unos 15,6, que se vuelven 15. Entonces quedan 3 GB para el sistema, el techo es 12, y el equipo reserva **mín(11, 12) = 11 GB**.
6. **El heap** es lo reservado, menos los buffers, menos el margen: 11 − 2 − 1 = **8 GB**, exactamente lo que se indicó.

**Ya no hay techo de 2 GB en el heap.** Ese techo limitaba a cualquier equipo a unos 10 millones de sesiones, fuera cual fuera la RAM.

| RAM de la VM | Memoria del CGNAT pedida | Reservado | Heap del CGNAT | Sesiones, aprox. |
|--------------|--------------------------|-----------|----------------|------------------|
| 8 GB         | estimación (3 GB)        | 5 GB      | 2 GB           | 6 millones       |
| 16 GB        | 8 GB                     | 11 GB     | 8 GB           | 27 millones      |
| 32 GB        | 16 GB                    | 19 GB     | 16 GB          | 56 millones      |

Cuando el techo recorta lo deseado, el log del ajuste avisa cuántos GB faltaron. Por debajo de 2 GB el equipo no reserva nada y arranca en el perfil conservador, que funciona pero no tiene rendimiento.

# Memoria por estructura

| Estructura | Dimensionamiento | Orden de magnitud |
|------------|------------------|-------------------|
| Bitmap de puertos | `block-size` bits por suscriptor activo | 64 bytes con bloques de 512 → \~13 MB para 200 mil suscriptores |
| Sesiones   | Un pool y dos tablas por worker | \~300 bytes por sesión, medido con 2 millones de sesiones |
| Propiedad de bloque (modo dinámico) | 4 bytes por bloque, por porción de worker |                   |

La tabla de sesiones se ajusta con:

```
nat
 cgnat
  session-table buckets <n> memory <MB>
  exit
 exit
```

El valor por defecto es 16 mil buckets. **El número de** `**memory**` **no dimensiona nada:** las tablas, como todas las sesiones, quedan en el heap principal del dataplane, y es ese heap el que se llena.

# Cuando el heap se llena

El equipo **rechaza la sesión nueva y la cuenta**, y el dataplane sigue en pie: las sesiones que ya existen siguen traduciendo. El contador aparece como `no memory for a new session`. Antes de eso el dataplane caía entero, llevándose a todos los suscriptores.

# Cómo saber si salió bien

Después del reboot, `show cgnat memory` dice que el número indicado ya está vigente y muestra cuántas sesiones caben todavía.

# Ver también

* Vuelva a [Núcleos y memoria: lo que usa el dataplane](/s/wiki-es/doc/nucleos-y-memoria-lo-que-usa-el-dataplane-qU0EygjW10)
