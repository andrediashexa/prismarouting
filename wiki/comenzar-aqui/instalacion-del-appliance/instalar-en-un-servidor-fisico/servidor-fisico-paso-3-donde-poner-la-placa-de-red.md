# Servidor físico, paso 3: dónde poner la placa de red

En un servidor con dos procesadores, el slot donde queda la placa de red cambia el rendimiento. Esta página explica por qué y cómo elegir.


:::info
**En pocas palabras:** use un slot PCIe x8 o mayor, y ponga todas las placas de tráfico conectadas al mismo procesador.

:::

# Por qué importa el slot

En un servidor con dos procesadores, cada uno tiene **su** memoria y **sus** slots PCIe. Ese arreglo se llama **NUMA**. Un procesador puede usar la memoria y los slots del otro, pero paga un peaje: el dato cruza un puente entre los dos.

Prisma lo sabe. Pone los workers en el procesador donde está conectada la placa, para que ningún paquete pague el peaje. Para que eso funcione:


1. **Todas las placas de tráfico en el mismo procesador.** Con placas en procesadores distintos, la mitad del tráfico cruza el puente.
2. **Memoria en todos los canales de ese procesador.** En esa memoria quedan las sesiones y los paquetes.
3. **Slot PCIe x8 o mayor** (Gen3 o más nuevo). Un slot x4 limita una placa de 10 o 25 Gb de dos puertos.

# Cómo saber qué slot es de qué procesador

* El **manual de la placa madre** tiene un dibujo con esa información; busque "CPU1" y "CPU2" junto a los slots.
* Una vez instalado, el propio Prisma muestra en qué procesador quedó cada placa, en `show system tuning advice`.

¿Servidor con un solo procesador? Basta con usar un slot x8 o mayor.

# Próximo paso

[Paso 4: grabar la ISO e instalar](/s/wiki-es/doc/servidor-fisico-paso-4-grabar-la-iso-e-instalar-1YSul5LMmr)
