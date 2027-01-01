# VM: placas de red virtuales

Esta página explica cómo trata el equipo cada tipo de placa de red en una VM: virtio, placa física pasada por el hipervisor y placa agregada con la VM encendida.

# Qué placa acepta el equipo

| Situación | Qué hace el equipo |
|-----------|--------------------|
| Placa **virtio** | Es el caso común y el más probado. Se entrega al dataplane como cualquier placa PCI |
| Placa **virtio legacy** (la que QEMU asigna a una VM sin IOMMU) | También se entrega, desde la versión 0.121. Antes de eso el dataplane arrancaba y no tomaba el puerto, sin decir por qué |
| Interfaz **sin dirección PCI** (bridge, bond, veth, `lo`) | No se puede entregar al dataplane. El equipo arranca, enruta y no reenvía, y el autotest de arranque lo indica |

# VM sin IOMMU

La **IOMMU** es la pieza que limita la memoria a la que una placa puede acceder, como un portero entre la placa y la RAM. La mayoría de las VM no tienen IOMMU virtual. El equipo lo detecta en el arranque y vincula la placa al dataplane con el driver `uio_pci_generic` en lugar de `vfio-pci`.

|     | Con IOMMU | Sin IOMMU |
|-----|-----------|-----------|
| Driver utilizado | `vfio-pci` | `uio_pci_generic` |
| Qué gana o pierde usted | La placa solo alcanza la memoria que recibió, así que un defecto en el dataplane no escribe fuera de ella | Reenvía igual, sin esa protección |
| Dónde verificarlo | `show hardware` indica, por cada placa aún no entregada, a qué driver la moverá el equipo | Lo mismo  |

# Placa física pasada a la VM

Una placa física entregada a la VM por el hipervisor (*PCI passthrough*) se trata como cualquier placa PCI del equipo. El dataplane la reclama con la misma regla y con el nombre que le dio Linux.

* En una VM sin IOMMU virtual, va a `uio_pci_generic`, como una placa virtio. Hasta la 0.141.0 una placa física con ese driver no llegaba al dataplane, que arrancaba sin ella. Desde la 0.141.1 reenvía.
* `uio_pci_generic` necesita una interrupción INTx legacy. Una placa que solo tiene MSI-X es rechazada por él, y el equipo lo dice en el arranque. Lo que habilita `vfio-pci` es activar una IOMMU para la VM.

En esa placa vale todo lo que [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd) dice sobre placas físicas. Es en ella donde una medición de rendimiento significa algo.

# Placa agregada con la VM encendida

Una placa que el hipervisor agrega a la VM con el equipo en ejecución reenvía **de inmediato**, sin reiniciar nada:

| Etapa | Qué sucede |
|-------|------------|
| La placa aparece | El equipo solo la toma si la regla del arranque también la tomaría. Una placa con dirección IPv4 o con la ruta predeterminada queda con Linux |
| El equipo la toma | Entra en el dataplane por **AF_XDP**, con el nombre que le dio Linux y la MAC de la propia placa |
| Usted la configura | Como cualquier otra: `interface <nombre>`, dirección, `no shutdown`, `commit` |
| `show interface` | Advierte, debajo del conteo, que fue agregada con el equipo en ejecución y que reenvía por AF_XDP hasta que el dataplane se reinicie |
| `system dataplane restart` | Pasa la placa al modo definitivo (DPDK), en la ventana que usted elija. Un reboot hace lo mismo |

**AF_XDP** es un camino en el que la placa la sigue leyendo el driver del kernel. Cuesta velocidad, no corrección. En una placa virtio de una sola cola, el propio kernel advierte que el envío queda en un modo más lento.


:::warning
`system dataplane restart` detiene el reenvío hasta que el dataplane vuelve y **descarta el bloque de puertos y las sesiones de todos los suscriptores**. El dataplane vuelve con la configuración **guardada**: lo que se aplicó con `commit` y no se guardó no vuelve. La pantalla indica el costo antes de actuar. Medido en una VM: 18 segundos sin reenviar.

:::

# Próximo paso

[VM: MTU y colas de la placa virtual](/s/wiki-es/doc/vm-mtu-y-colas-de-la-placa-virtual-QqeLF0BbzL)
