# VM de Proxmox, paso 4: crear la VM

Cómo crear la VM con el procesador, la memoria y el disco como Prisma los necesita. La mayoría de los problemas de rendimiento en VM vienen de algún ítem de esta página.

# El comando

Ejemplo de una VM con 8 vCPUs y 16 GB, para una placa conectada al procesador 1 del host (el nodo NUMA 1):

```
qm create <vmid> --name prisma01 --ostype l26 \
  --machine q35 --cpu host --sockets 1 --cores 8 \
  --memory 16384 --balloon 0 --hugepages 1024 \
  --numa 1 --numa0 cpus=0-7,hostnodes=1,memory=16384,policy=bind \
  --scsihw virtio-scsi-single --scsi0 local-lvm:64,iothread=1,discard=on,ssd=1 \
  --net0 virtio,bridge=vmbr0,firewall=0 \
  --agent enabled=1 --tablet 0 \
  --ide2 local:iso/prisma-routing-<versión>.iso,media=cdrom --boot order='scsi0;ide2'
```

Para saber en qué nodo está la placa: `cat /sys/bus/pci/devices/0000:5e:00.0/numa_node`.

# Qué hace cada parte

| Parte | Por qué |
|-------|---------|
| `--cpu host` | **la más importante.** El tipo por defecto de Proxmox oculta recursos del procesador que Prisma usa (páginas de 1 GB, AVX2). El tipo `qemu64` es todavía peor: no tiene SSE4.2, y sin SSE4.2 el reenvío ni arranca |
| `--sockets 1` | la VM entera en un solo procesador, cerca de la placa |
| `--balloon 0` | impide que Proxmox le quite memoria a la VM mientras corre |
| `--hugepages 1024` | la memoria de la VM sale de las páginas de 1 GB reservadas en el paso 2 |
| `--numa0 ... hostnodes=1,policy=bind` | ata la memoria de la VM al procesador de la placa |
| `--machine q35` | necesario para entregar la placa a la VM en el paso 5 |
| `iothread=1` | el disco gana un hilo propio y no estorba a los vCPUs |
| disco de 64 GB | el sistema usa 8 GB y el volumen de log 30 GB |
| `--net0 ... firewall=0` | la placa de **gestión**, sin el firewall de Proxmox en el camino |
| `--agent enabled=1` | Proxmox puede apagar el equipo correctamente y hacer backup |

# ¿Cuántos vCPUs dar?

Regla práctica: la VM entera debe caber en los núcleos físicos libres de **un** procesador del host, sin compartir núcleo con otra VM. El paso 7 muestra una tabla que genera el propio equipo.

# Próximo paso

[Paso 5: entregar la placa a la VM](/s/wiki-es/doc/vm-de-proxmox-paso-5-entregar-la-placa-a-la-vm-911nOLGw15)
