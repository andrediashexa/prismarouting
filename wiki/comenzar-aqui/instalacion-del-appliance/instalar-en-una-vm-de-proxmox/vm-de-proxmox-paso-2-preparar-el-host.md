# VM de Proxmox, paso 2: preparar el host

Tres ajustes en el propio servidor Proxmox, hechos una sola vez. Sin ellos, los pasos siguientes no funcionan.


:::info
**En pocas palabras:** activar la IOMMU, reservar memoria en páginas grandes y dejar el procesador al máximo.

:::

# 1. Ajuste el BIOS del host

Los mismos ajustes de un servidor físico: VT-d activado, perfil Performance, C-states desactivados. La lista explicada está en [Ajustar el BIOS](/s/wiki-es/doc/servidor-fisico-paso-2-ajustar-el-bios-u1BDoB0jmH).

# 2. Active la IOMMU y reserve hugepages

Abra `/etc/default/grub` en el host y deje la línea así:

```
GRUB_CMDLINE_LINUX_DEFAULT="quiet intel_iommu=on iommu=pt default_hugepagesz=1G hugepagesz=1G hugepages=16"
```

Qué hace cada parte:

* `intel_iommu=on` activa la IOMMU, que permite entregar una placa a la VM. En procesador AMD ya viene activada.
* `iommu=pt` le ahorra al propio host la traducción de la IOMMU, que no necesita.
* `hugepages=16` reserva 16 GB en **páginas grandes** de 1 GB para la VM. Cambie 16 por la memoria que tendrá la VM.


:::info
**¿Qué son las hugepages?** El procesador divide la memoria en páginas. Páginas grandes (1 GB en lugar de 4 KB) significan menos trabajo de direccionamiento en cada paquete. Prisma usa hugepages dentro de la VM, y la VM anda mejor si el host también le da su memoria en hugepages.

:::

Aplique y cargue los módulos que entregan placas a las VMs:

```
update-grub
printf 'vfio\nvfio_iommu_type1\nvfio_pci\n' >> /etc/modules
update-initramfs -u -k all
reboot
```

¿Host con ZFS en la raíz? La línea está en `/etc/kernel/cmdline` y se aplica con `proxmox-boot-tool refresh`.

# 3. Deje el procesador al máximo

```
apt install linux-cpupower
cpupower frequency-set -g performance
```

Este ajuste se pierde en cada reinicio del host: ponga el comando en `cron` con `@reboot`.

# Cómo saber si salió bien

| Comando en el host | Qué debe ver |
|--------------------|--------------|
| `dmesg \| grep -e DMAR -e IOMMU` | `IOMMU enabled` (Intel) o `AMD-Vi` (AMD) |
| `grep HugePages_Total /proc/meminfo` | el número que pidió |

# Próximo paso

¿Eligió SR-IOV? [Paso 3: crear las VFs](/s/wiki-es/doc/vm-de-proxmox-paso-3-crear-las-vfs-de-sr-iov-VGhVXZxcp6). Si no, salte al [Paso 4: crear la VM](/s/wiki-es/doc/vm-de-proxmox-paso-4-crear-la-vm-dEfOwVpPK1).
