# Núcleos: cuántos reenvían y cuántos sobran

Esta página explica cómo reparte el equipo los núcleos entre el reenvío y todo lo demás, y cómo devolver núcleos al plano de control en una máquina grande.

# El reparto por defecto

El equipo le entrega al dataplane **todos los núcleos físicos del procesador que atiende la placa de red, menos el primero**.

* Esos núcleos quedan aislados: el planificador de Linux no pone nada más en ellos, y cada uno corre un thread de reenvío que nunca duerme.
* El primer núcleo queda para el sistema operativo, el enrutamiento, la VTY, el SSH y el thread principal del dataplane.

| Núcleos del procesador | Reenviando | Para todo lo demás |
|-----------------------:|-----------:|-------------------:|
| 4                      | 3          | 1                  |
| 8                      | 7          | 1                  |
| 32                     | 31         | 1                  |

En un equipo de 4 u 8 núcleos eso es equilibrado. En un procesador de 32 núcleos, no: son 31 núcleos reenviando y **uno** cargando todo lo que no reenvía.

Y el thread principal del dataplane, que está en ese mismo núcleo, necesita detener el reenvío por un instante una vez por segundo para hacer el mantenimiento de las sesiones. Cuanto más trabajo de control compite por ese núcleo, más espera para ser planificado, y el reenvío espera con él.

# Devolver núcleos

`workers <n>`, en `system` > `cpu` en la VTY, limita cuántos núcleos físicos se vuelven threads de reenvío. (Desde la 0.146.1. Antes, solo editando `PRISMA_MAX_WORKERS` en `/etc/prisma-routing/tune.env`.)

* **Viene vacío**, y vacío significa sin límite: exactamente el comportamiento de arriba.
* Al completarlo, los núcleos liberados dejan de estar aislados y vuelven al planificador, donde el enrutamiento y la VTY pueden usarlos de verdad.

Cada núcleo devuelto es esa porción de la capacidad de reenvío. No existe un valor por defecto, porque el intercambio depende de cuánto trabajo de control carga el equipo. Un equipo que solo recibe ruta por defecto casi no tiene plano de control. Uno que recibe dos tablas llenas, rehace política BGP y además atiende consultas tiene bastante.

## Cuántos arranques cuesta el cambio

**Bajar el número de workers cuesta un arranque; subirlo cuesta dos, y el segundo es diferente.** Medido:

| Lo que usted hace | Próximo arranque | El arranque siguiente |
|-------------------|------------------|-----------------------|
| Baja el límite (menos workers) | Ya arranca con menos workers | Los núcleos liberados salen del aislamiento y vuelven al planificador |
| Sube el límite, o borra el valor | Arranca **en modo conservador**: sin workers, sin hugepages, sin placa de datos | Arranca con el plan completo |

El modo conservador del segundo caso no es un defecto. El equipo no puede fijar un worker en un núcleo que el kernel todavía no aisló, y aislar es cosa de la línea de comandos del kernel, que solo vale en el arranque siguiente.


:::warning
Aun así, es un equipo sin reenvío durante un arranque. **Programe este cambio para una ventana**, y revise el self-test del primer arranque antes de darlo por cerrado.

:::


:::info
**El self-test de arranque dice de qué lado está su equipo.** Imprime cuántos núcleos quedaron para el plano de control y avisa cuando quedó **uno** habiendo más de uno aislado: había un núcleo para devolver y no se devolvió. Un equipo de dos núcleos no recibe ese aviso, porque no tiene nada que devolver.

:::

# El plano de control queda fijado a sus núcleos

En cada arranque, el equipo fija el sistema, el enrutamiento, el SSH, la VTY y los contenedores de control a todos los núcleos que el kernel no aisló. El dataplane corre en un grupo aparte, con los workers en sus núcleos. `show system cpu` muestra a qué núcleos está fijado el plano de control.

Antes eso era solo herencia. Medido en un equipo de 4 núcleos con 1 a 3 aislados: el enrutamiento y el SSH podían correr en cualquiera de los cuatro, y un shell que pidiera el núcleo 3 lo conseguía. Ahora el mismo pedido se rechaza.

Quien decide cuánta CPU tiene el plano de control es el reparto de los núcleos por rol. Es una decisión de dimensionamiento, no un límite de proceso.

# Próximo paso

[Núcleos por rol](/s/wiki-es/doc/nucleos-por-rol-lPlTKJhnSN)
