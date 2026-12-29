# VM de Proxmox, paso 7: fijar los núcleos

El ajuste que quita los últimos tropiezos de la VM: atar cada vCPU a un núcleo del host. El propio equipo genera todo listo para usted.

# Por qué hacerlo

Cada worker de Prisma pasa el 100% del tiempo leyendo la placa, sin pausa. Si Proxmox pone dos workers en el mismo núcleo físico, u otra VM en el núcleo de un worker, ese worker se vuelve más lento y pierde paquetes. El tiempo que el host le "roba" a la VM aparece como **steal**.

Fijar los núcleos lo resuelve: cada vCPU gana un núcleo del host solo para ella.

# 1. Junte dos datos en el host

```
lscpu -e=CPU,NODE,SOCKET,CORE
cat /sys/bus/pci/devices/0000:5e:00.0/numa_node
```

El primero lista los núcleos del host; el segundo dice en qué procesador está la placa.

# 2. Pida el ajuste al equipo

En la VTY de Prisma:

```
prisma> show system tuning advice host-topology
```

Pegue la salida de `lscpu`. En una línea aparte, escriba `nic-node <n>` con el número del segundo comando. Termine con una línea vacía.

# 3. Aplique lo que devuelve

El equipo devuelve tres cosas listas:


1. **Un hookscript**: guárdelo en el host como `/var/lib/vz/snippets/prisma-pin.sh` y enlácelo con `qm set <vmid> --hookscript local:snippets/prisma-pin.sh`.
2. **Líneas** `**qm set**` de memoria: ejecútelas en el shell del host.
3. **Una línea para el kernel del host** con `isolcpus`: póngala en `/etc/default/grub`, ejecute `update-grub` y reinicie el host. Impide que cualquier otra cosa use los núcleos de la VM.

Después, **apague y encienda** la VM desde Proxmox. Reiniciar desde adentro no alcanza para que el hookscript valga.

La misma salida trae una tabla de 4 a 32 vCPUs que dice cuántos workers rinde cada tamaño. Úsela para dimensionar una VM nueva.

# Próximo paso

[Paso 8: verificar y errores comunes](/s/wiki-es/doc/vm-de-proxmox-paso-8-verificar-y-errores-comunes-wc5VhVEbhR)
