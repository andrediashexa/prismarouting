# VM de Proxmox, paso 5: entregar la placa a la VM

Cómo conectar la placa de tráfico a la VM, según la forma elegida en el paso 1.

# Placa entera o VF de SR-IOV

Use la dirección PCI de la placa (o de la VF, anotada en el paso 3):

```
qm set <vmid> --hostpci0 0000:5e:00.0,pcie=1
qm set <vmid> --machine q35,viommu=intel
```

La segunda línea le da a la VM una **IOMMU virtual**. Con ella, Prisma maneja la placa de la forma más segura (`vfio-pci`).


:::warning
**Con una VF de SR-IOV, la IOMMU virtual es obligatoria.** Sin ella, Prisma usa otro modo (`uio_pci_generic`), que no acepta VFs, y la placa queda fuera del reenvío. Las placas NVIDIA ConnectX son la excepción: funcionan con o sin ella.

:::

¿Prefiere usar nombres en lugar de direcciones? En *Datacenter → Resource Mappings → PCI Devices* dele un nombre a la placa y use `--hostpci0 mapping=<nombre>,pcie=1`.

# Placa virtual (virtio)

```
qm set <vmid> --net1 virtio,bridge=vmbr1,queues=8,firewall=0,mtu=1
```

| Parte | Por qué |
|-------|---------|
| `queues=8` | una cola por worker. Con una sola cola, un único worker recibe todo el tráfico, por más vCPUs que tenga la VM |
| `firewall=0` | una etapa menos en el camino de cada paquete |
| `mtu=1` | la placa usa la MTU del bridge. Para una MTU mayor, súbala antes en el bridge y en el puerto físico |

# Próximo paso

[Paso 6: instalar Prisma en la VM](/s/wiki-es/doc/vm-de-proxmox-paso-6-instalar-prisma-en-la-vm-JiLUEXiBs5)
