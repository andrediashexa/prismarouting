# VM: fijar vCPU y memoria en el anfitrión

Esta página muestra cómo darle al equipo la topología del anfitrión para que genere la afinación completa del hipervisor: en qué CPU del host queda cada vCPU, y dónde queda la memoria de la VM.

# 1. Pegue la topología del host

```
prisma> show system tuning advice host-topology
```


1. Pegue la salida de `lscpu -e=CPU,NODE,SOCKET,CORE` del host.
2. En una línea aparte, escriba `nic-node <n>` con el nodo NUMA de la placa (`cat /sys/bus/pci/devices/<pci>/numa_node`).
3. Si quiere saber dónde está ahora la memoria de la VM, pegue también la salida de `numastat -p <pid de qemu de la VM>`.
4. Termine con una línea vacía.

# 2. Dónde coloca el equipo cada cosa

Observe cómo cada rol obtiene su lugar en el nodo NUMA de la placa, y qué queda fuera de él:

```mermaid
%%{init: {"theme": "base", "themeVariables": {"fontSize": "15px", "primaryColor": "#FFFFFF", "primaryBorderColor": "#B9C8BE", "primaryTextColor": "#14211A", "lineColor": "#6F8277", "edgeLabelBackground": "#FFFFFF", "clusterBkg": "#F5F8F6", "clusterBorder": "#D5E0D8", "actorBkg": "#FFFFFF", "actorBorder": "#B9C8BE", "noteBkgColor": "#FFF6DF", "noteBorderColor": "#E5B84A", "signalColor": "#4F6157", "signalTextColor": "#14211A", "sequenceNumberColor": "#FFFFFF"}, "flowchart": {"curve": "basis", "padding": 14, "nodeSpacing": 36, "rankSpacing": 70}}}%%
flowchart LR
    subgraph no["Nodo NUMA de la placa"]
        N1["1.er núcleo físico<br/><small>hilo principal</small>"]
        N1b["Hermano de HT del 1.er núcleo<br/><small>plano de control</small>"]
        W(["<b>Workers</b><br/><small>un núcleo físico cada uno</small>"])
        Q["Últimos hermanos que quedan<br/><small>otros hilos de QEMU</small>"]
        M[("Memoria de la VM<br/><small>páginas de 1 GB</small>")]
    end
    subgraph outro["Otro nodo"]
        V["Otras VM"]
    end
    W -- "los buffers y el DMA<br/>de la placa quedan aquí" --> M
    N1 -. "está casi siempre inactivo,<br/>así que el hermano es el lugar más tranquilo" .-> N1b
    classDef prisma fill:#2FB52F,stroke:#1E8F1E,color:#FFFFFF
    class W prisma
```

Con la topología pegada, el equipo coloca:

* el hilo principal en el primer núcleo físico del nodo de la placa;
* el plano de control en el hermano de HT de ese núcleo (el hilo principal está casi siempre inactivo, así que es el lugar más tranquilo del nodo);
* cada worker en un núcleo exclusivo;
* los demás hilos de QEMU en los últimos hermanos que quedan;
* las demás VM en el otro nodo.

# 3. Aísle las CPU en la línea de comandos del kernel del host

Fijar no basta para mantener el resto lejos de esas CPU. Por eso la recomendación también trae la **línea de comandos del kernel del host**: `isolcpus`, `nohz_full` y `rcu_nocbs` en todas las CPU del host que recibe la VM.

| Opción | Qué hace |
|--------|----------|
| `isolcpus` | El planificador del host nunca coloca allí otra VM, un servicio del host o un hilo del kernel, a menos que esté fijado allí. No hay nada más que configurar |
| `nohz_full` y `rcu_nocbs` | Quitan de esos núcleos el tick del timer y los callbacks de RCU |


:::warning
Cambiar la línea de comandos del kernel requiere reiniciar el host, y el ajuste es estático. (Una partición de cpuset del cgroup hace lo mismo en tiempo de ejecución, pero Proxmox no la gestiona.)

:::

# 4. Ancle la memoria al nodo de la placa

La misma línea reserva la memoria de la VM en páginas de 1 GB en el nodo de la placa (`hugepagesz=1G hugepages=<nó>:<GB>`). Las líneas `qm set` anclan la memoria allí: `numa0: cpus=0-<n-1>,hostnodes=<nó>,memory=<MB>,policy=bind` con `hugepages: 1024`.

Los buffers del dataplane y el DMA de la placa viven en esa memoria. La memoria en el otro socket cuesta latencia y rendimiento en cada paquete.


:::info
`numa: 1` por sí solo no ancla nada. En el equipo de laboratorio, la VM tenía 16,1 GB en el nodo 1 y nada en el nodo 0: local por suerte del primer acceso a la memoria, no por anclaje.

:::

# 5. Use la tabla de dimensionamiento

Al final viene una tabla para VM de 4 a 32 vCPU, calculada por el propio ajuste del equipo. Muestra:

* cuántas vCPU quedan para el plano de control;
* si el hilo principal es dedicado;
* cuántos workers resultan;
* cuántos hilos del host reservar.

Es el número para decidir cuántas vCPU asignar a una VM nueva.

# Cómo saber si salió bien

Ejecute de nuevo `show system tuning advice` con tráfico casi nulo. Los workers deben girar a valores cercanos entre sí y el steal en las CPU del dataplane debe quedar por debajo de 1%.

# Próximo paso

[VM: qué mide una medición de rendimiento](/s/wiki-es/doc/vm-que-mide-una-medicion-de-rendimiento-g9ITnIitEl)
