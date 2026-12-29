# Instalar en una VM de Proxmox

La hoja de ruta para correr Prisma Routing en una máquina virtual de Proxmox VE con el mejor rendimiento posible. Son ocho pasos cortos; hágalos en orden.


:::info
**¿Por qué tantos pasos?** Con la configuración por defecto de Proxmox, una VM de router rinde bastante menos de lo que podría. Cada paso quita un obstáculo del camino de los paquetes. Si la VM es solo para probar, alcanzan los pasos 1, 4, 6 y 8.

:::

| Paso | Página | Qué hace usted |
|------|--------|----------------|
| 1    | [Cómo llega la placa de red a la VM](/s/wiki-es/doc/vm-de-proxmox-paso-1-como-llega-la-placa-de-red-a-la-vm-bYEsemUJp5) | elige entre placa entera, SR-IOV o placa virtual |
| 2    | [Preparar el host](/s/wiki-es/doc/vm-de-proxmox-paso-2-preparar-el-host-l6dRZ7fZHe) | activa la IOMMU y reserva memoria en Proxmox |
| 3    | [Crear las VFs de SR-IOV](/s/wiki-es/doc/vm-de-proxmox-paso-3-crear-las-vfs-de-sr-iov-VGhVXZxcp6) | solo si eligió SR-IOV en el paso 1 |
| 4    | [Crear la VM](/s/wiki-es/doc/vm-de-proxmox-paso-4-crear-la-vm-dEfOwVpPK1) | procesador, memoria y disco de la forma correcta |
| 5    | [Entregar la placa a la VM](/s/wiki-es/doc/vm-de-proxmox-paso-5-entregar-la-placa-a-la-vm-911nOLGw15) | conecta la placa de tráfico a la VM |
| 6    | [Instalar Prisma en la VM](/s/wiki-es/doc/vm-de-proxmox-paso-6-instalar-prisma-en-la-vm-JiLUEXiBs5) | instala y reinicia dos veces |
| 7    | [Fijar los núcleos](/s/wiki-es/doc/vm-de-proxmox-paso-7-fijar-los-nucleos-8VTJmUU36i) | ata cada vCPU a un núcleo del host |
| 8    | [Verificar y errores comunes](/s/wiki-es/doc/vm-de-proxmox-paso-8-verificar-y-errores-comunes-wc5VhVEbhR) | verifica todo y resuelve lo que faltó |

Los comandos son de Proxmox VE 8, ejecutados en el shell del host. En los ejemplos, `<vmid>` es el número de la VM, `enp94s0f0` es el nombre de un puerto y `0000:5e:00.0` es la dirección PCI de una placa: cámbielos por los de su servidor.

Lo que el equipo ya ajusta solo dentro de una VM está en [Ejecutar Prisma Routing en una máquina virtual](/s/wiki-es/doc/ejecutar-prisma-routing-en-una-maquina-virtual-et1W8N6fwr).
