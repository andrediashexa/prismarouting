# VM: la afinación que sugiere el equipo

Esta página muestra cómo pedirle al equipo un diagnóstico de la afinación de CPU y memoria en una VM, y qué recomienda. No se modifica nada solo: aplicar queda en sus manos.


:::info
**En pocas palabras:** `show system tuning advice` mide algunos segundos, indica lo que está mal con el número medido y devuelve las líneas exactas para el equipo y para el hipervisor.

:::

# Por qué una VM necesita afinación

En una VM, cada vCPU (procesador virtual) es un hilo del hipervisor. Un worker del dataplane (el núcleo que procesa paquetes) nunca suelta su CPU. Dos problemas pueden hacer que un worker sea más lento que los demás:

* dos vCPU de workers caen en el mismo núcleo físico (dos "hermanos" de HT, los dos lados de un núcleo con hyper-threading);
* otra VM comparte el hilo con uno de ellos.

El tiempo que el hipervisor le quita a la VM aparece como **steal** ("robado").

Fue lo que sucedió en un equipo de laboratorio. Con tráfico casi nulo, los cinco workers giraban entre 2,41 y 3,29 millones de vueltas por segundo, con 7,7% de steal. Al fijar cada vCPU en un hilo del host, en el nodo NUMA de la placa, un núcleo físico por worker, pasaron a 3,21–3,30 millones, y el steal quedó solo en el plano de control. (**NUMA** es la división de la máquina en nodos, cada uno con sus núcleos y su memoria; acceder a la memoria de otro nodo es más lento.)

# El comando

```
prisma> show system tuning advice
prisma> show system tuning advice seconds 10
```

## Qué muestra el equipo

* Lo que tiene: CPU, si es VM y de qué tipo, memoria y hugepages, cada placa del dataplane con sus colas y el worker de cada una, el layout, MTU y `tcp-mss`.
* Una medición de algunos segundos (5 por defecto), sin poner a cero ningún contador.
* Lo que está mal, siempre con el número medido, el límite y el porqué.

## Qué señala

| Problema | Límite |
|----------|--------|
| Workers desiguales | Un worker más de 15% por debajo de la mediana, sin tráfico |
| Steal en las CPU del dataplane | Por encima de 1% |
| Colas que no coinciden con los workers | Solo en las placas por donde reenvía el dataplane (vea más abajo) |
| Worker fuera del nodo NUMA de la placa |        |
| Menos hugepages de las que pidió el equipo |        |
| Hilo principal | Dedicado en un equipo ocioso, o compartido con un plano de control ocupado |

Sobre las colas: la placa de gestión en la VRF de gestión, una placa apagada o una sin dirección y sin lado de CGNAT aparecen como verificadas, con el motivo. No piden colas en el host ni reinicio del dataplane.

## Qué hacer

La recomendación viene en dos partes:

* **En el equipo:** las líneas exactas de la VTY, y si cada una requiere reinicio del dataplane o reboot.
* **En el hipervisor**, cuando es una VM: el principio, un *hookscript* de Proxmox (`/var/lib/vz/snippets/prisma-pin.sh`), las líneas `qm set` y un bloque `<cputune>` de libvirt, generados a partir del rol de cada vCPU de este equipo.

Los números de las CPU del host vienen como `HOST_*`, y el script se niega a ejecutarse mientras quede alguno. Para que el equipo complete esos números, pegue la topología del host, como explica la página siguiente.

# Próximo paso

[VM: fijar vCPU y memoria en el anfitrión](/s/wiki-es/doc/vm-fijar-vcpu-y-memoria-en-el-anfitrion-MbOP5F9piU)
