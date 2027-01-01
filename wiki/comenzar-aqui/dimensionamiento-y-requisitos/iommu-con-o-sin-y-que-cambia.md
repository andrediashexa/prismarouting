# IOMMU: con o sin, y qué cambia

Esta página explica qué driver recibe la placa con y sin IOMMU, y cómo leer el mensaje cuando falla la entrega de la placa al dataplane.

La **IOMMU** es la pieza del procesador que limita la memoria a la que puede acceder cada placa, como un portero entre la placa y la RAM.


:::info
**En pocas palabras:** con IOMMU la placa va a `vfio-pci`, protegido. Sin IOMMU va a `uio_pci_generic`, que reenvía igual pero sin esa protección. Active la IOMMU en el firmware si la máquina la tiene.

:::

# Con o sin IOMMU

|     | Con IOMMU en el firmware | Sin IOMMU |
|-----|--------------------------|-----------|
| Driver | `vfio-pci`               | `uio_pci_generic` |
| Protección | Un defecto en el dataplane no puede escribir en memoria que el dispositivo nunca recibió | **Ninguna** de esas |
| Por qué | `vfio-pci` pasa el dispositivo por la IOMMU | Sin IOMMU, `vfio-pci` carga y rechaza todo dispositivo |

Sin IOMMU, el equipo **dice en pantalla** qué driver está usando:

```
bind: no IOMMU groups on this box, so vfio-pci cannot take a device.
      Using uio_pci_generic, which has no IOMMU protection.
```

La elección se hace donde se puede explicar, y no se descubre como un bind (la vinculación de la placa al driver) que falla sin motivo aparente.

Active la IOMMU en el firmware (`VT-d` en Intel, `AMD-Vi` en AMD) si la máquina la tiene. Es una opción del firmware, no un ajuste del producto.

# Cuando falla la entrega de la placa

Si la placa no acepta el driver, el equipo dice en qué estado quedó. El peor estado de todos, una placa sin ningún driver, se dice con todas las letras:

```
bind: 0000:5e:00.0 did NOT bind to vfio-pci; it is on no driver at all now.
      The dataplane will start without it. 'dmesg' says why vfio-pci
      refused the device.
```

Después viene el consejo, y es **el de su equipo**.

**En un equipo con IOMMU:**

```
      This box has IOMMU groups, so the kernel command line is not the
      cause: vfio-pci is being offered a device it will not take.
      Read this, on the box:
        /sys/bus/pci/devices/0000:5e:00.0/iommu_group
      A device with no group of its own cannot go, and a group whose
      other members are still held by host drivers cannot either.
```

**En un equipo sin IOMMU:**

```
      This box has no IOMMU groups, which is why vfio-pci was not
      tried. uio_pci_generic needs a legacy INTx interrupt, and a
      device that has only MSI-X is refused. Enabling an IOMMU in the
      firmware and on the kernel command line is what makes vfio-pci
      available instead.
```


:::info
Durante un tiempo los dos equipos recibían la misma frase, que mandaba revisar `intel_iommu=on` en la línea de comandos del kernel. Estaba equivocada en los dos. Si vio esa frase en una versión antigua, ignórela y siga el consejo de arriba que corresponde a su equipo.

:::

# Ver también

* [VM: placas de red virtuales](/s/wiki-es/doc/vm-placas-de-red-virtuales-azSZynO48E): IOMMU en una máquina virtual
* Vuelva a [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd)
