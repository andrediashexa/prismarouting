# Ejecutar Prisma Routing en una máquina virtual

Esta página dice qué necesita una máquina virtual para que el equipo reenvíe tráfico, y qué cambia en ella respecto a un servidor físico. Es para quien va a evaluar el producto en un hipervisor, o ponerlo en producción en uno.


:::info
**¿Quiere el paso a paso?** La guía [Instalar en una VM de Proxmox](/s/wiki-es/doc/instalar-en-una-vm-de-proxmox-p29wAdK4Os) va de la creación de la VM al rendimiento máximo, en ocho pasos cortos. Esta página y sus hijas explican lo que el equipo ajusta solo en una VM.

:::


:::info
**En pocas palabras:** dé a la VM al menos 6 GB de RAM (8 GB recomendado) y un procesador con SSE4.2. Evalúe solo después del segundo arranque. Use placas virtio con varias colas, y mida el rendimiento de producción en una placa física, no en la VM.

:::

# Lo esencial

| Recurso | Qué solicitar | Por qué |
|---------|---------------|---------|
| RAM     | **6 GB como mínimo, 8 GB recomendado** | Con 4 GB el equipo arranca, pero no reenvía |
| Procesador | **SSE4.2** (AVX2 se aprovecha cuando existe) | Sin SSE4.2 el dataplane muere al arrancar. El modelo genérico `qemu64` no lo tiene |
| Placa de red | **virtio**    | Es el caso común y el más probado |
| Arranques | **evalúe a partir del segundo** | El ajuste de memoria y de núcleos solo vale a partir del arranque siguiente a la instalación |

# Hoja de ruta

| Página | Qué responde |
|--------|--------------|
| [VM: memoria y procesador](/s/wiki-es/doc/vm-memoria-y-procesador-IUo3Up0izx) | Cuánta RAM, qué modelo de procesador, y qué hace el equipo sin páginas de 1 GB |
| [VM: placas de red virtuales](/s/wiki-es/doc/vm-placas-de-red-virtuales-azSZynO48E) | Virtio, VM sin IOMMU, placa física pasada a la VM y placa agregada con la VM encendida |
| [VM: MTU y colas de la placa virtual](/s/wiki-es/doc/vm-mtu-y-colas-de-la-placa-virtual-QqeLF0BbzL) | Con qué MTU arrancan las interfaces y por qué las colas limitan los workers |
| [VM: apagar y el agente de QEMU](/s/wiki-es/doc/vm-apagar-y-el-agente-de-qemu-LT5Hs7dSqV) | Cómo apagar sin perder registros de retención |
| [VM: la afinación que sugiere el equipo](/s/wiki-es/doc/vm-la-afinacion-que-sugiere-el-equipo-HtQj0WnvgC) | Qué mide y qué recomienda `show system tuning advice` |
| [VM: fijar vCPU y memoria en el anfitrión](/s/wiki-es/doc/vm-fijar-vcpu-y-memoria-en-el-anfitrion-MbOP5F9piU) | Cómo generar la afinación del hipervisor a partir de la topología del host |
| [VM: qué mide una medición de rendimiento](/s/wiki-es/doc/vm-que-mide-una-medicion-de-rendimiento-g9ITnIitEl) | Por qué un número de rendimiento en una VM no es el del equipo |

# Ver también

* [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd): cuánta máquina y cuántas direcciones exige su caso
* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM): la instalación en disco, paso a paso
* [Configuración de interfaz](/s/wiki-es/doc/configuracion-de-interfaz-5s5Ar68nsg): `mtu`, direcciones y el bloque `interface`
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I): el autotest de arranque y lo que indica
* [Gestión en una VRF propia](/s/wiki-es/doc/gestion-en-una-vrf-propia-ibjQgO0n3X): la placa de gestión (en una VM, en general virtio) en una VRF propia, con su gateway
