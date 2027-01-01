# VM: MTU y colas de la placa virtual

Esta página explica dos cosas que la placa virtual le impone al equipo: el tamaño máximo de trama (MTU) y cuántas colas de recepción tiene.

# La MTU que soporta la placa virtual

La **MTU** es el paquete más grande que acepta una interfaz. Toda placa virtual que configura el hipervisor anuncia un máximo, en general 1500.

Desde la 0.152.1 el equipo arranca toda interfaz sin `mtu` en **1500**, su valor por defecto. Así, una placa virtual común ya acepta el puerto. Una placa que no acepta ni ese valor rechaza el puerto: queda en error y no reenvía nada.

| Qué hace el equipo | Consecuencia |
|--------------------|--------------|
| Lee en el arranque el máximo de cada placa que va a tomar | El número viene del hipervisor, no de una suposición |
| Cuando alguna placa tomada tiene un máximo **por debajo de 1500**, hace que **todas** las interfaces arranquen en el **menor** máximo entre las placas tomadas | En una VM con una placa de 1400 junto a una de 9000, la de 9000 también arranca en 1400 |
| Acepta `mtu <n>` en el bloque de la interfaz después | Así se sube el puerto que soporta más |

Para transportar tramas mayores que 1500 en una VM:


1. Aumente la MTU de la placa virtual, en el hipervisor.
2. Configure `mtu <n>` en la interfaz. El equipo lee el nuevo máximo de la placa en el arranque siguiente.


:::info
Un equipo instalado antes de la 0.152.1 sigue en 9000: la actualización escribió `mtu 9000` en sus interfaces.

:::

# Varias colas en la placa virtual (multiqueue)

Los **workers** son los núcleos que el dataplane usa para procesar paquetes. Cada cola de la placa entrega paquetes a un worker. El equipo le pregunta a la placa cuántas colas tiene, y solo ese número de workers recibe paquetes de ella.

Una placa virtual con **una** cola en una VM de ocho núcleos hace que un worker reciba todo. El informe de arranque lo indica en una línea por placa, con el límite, en lugar de dejar el equipo lento sin explicación.

| Colas en la placa virtual | Workers que reciben paquetes |
|---------------------------|------------------------------|
| 1                         | 1, sin importar el número de núcleos |
| Igual o mayor que el número de workers | Todos                        |

Para aprovechar los núcleos de la VM, active en el hipervisor varias colas en la placa virtual (la opción suele llamarse *multiqueue*), con un número igual al de workers. El equipo vuelve a leer las colas en cada arranque.

# Próximo paso

[VM: apagar y el agente de QEMU](/s/wiki-es/doc/vm-apagar-y-el-agente-de-qemu-LT5Hs7dSqV)
