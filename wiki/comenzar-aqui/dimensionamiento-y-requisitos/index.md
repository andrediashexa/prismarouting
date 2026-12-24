# Dimensionamiento y requisitos

Cuánta máquina y cuántas direcciones públicas exige su caso. Léalo antes de comprar hardware o de cerrar el bloque de IPv4.

# Requisitos de máquina

| Recurso | Mínimo | Por qué |
|---------|--------|---------|
| RAM     | **6 GB** (8 GB recomendado) | con menos, el equipo arranca y no reenvía: medido con 4 GB, el dataplane queda sin ninguna placa |
| CPU     | **SSE4.2** | el binario de VPP asume SSE4.2 y usa AVX cuando existe |
| Placas de red | **1**  | una basta, y el equipo entrega esa misma placa al dataplane llevándose consigo la dirección de gestión; dos es el formato de un appliance en el rack |
| Disco   | **raíz de 8 GB, más el volumen de log** | el instalador nunca deja la raíz con menos de 8 GB; el volumen de log tiene 30 GB por defecto y puede ser menor (sección *Volumen de log*) |


:::warning
**Una CPU sin SSE4.2 no es un problema lento, es un problema mudo.** VPP muere con `SIGILL` en milisegundos y, con `Restart=always`, el síntoma se convierte en un bucle de reinicio que no dice nada sobre la causa. Por eso el self-test de arranque verifica el conjunto de instrucciones **antes** de mirar VPP.

:::

Medido durante la validación: con 2 GB la ISO reporta `Out of memory: Killed process (vpp)` con VPP ocupando apenas **19 MB residentes**: no era el glotón, era la víctima elegida. Instalado en disco el consumo baja, porque no hay la superposición en RAM, pero el piso de un equipo que reenvía es 6 GB, por el motivo de la tabla anterior.


:::warning
**Por debajo de 6 GB el equipo no reenvía.** En una VM de 4 GB arranca en el perfil conservador, sin hugepages, y el dataplane no recibe ninguna placa.

:::

Medido en una VM con 8 núcleos, después del reboot que aplica el ajuste:

| RAM | Qué hace el equipo |
|-----|--------------------|
| 4 GB | arranca en el perfil conservador, sin hugepages: el dataplane no recibe placa y **no reenvía nada** |
| 6 GB | reenvía, con 1 GB de heap: caben unos 2,7 millones de sesiones |
| 8 GB | reenvía, con 2 GB de heap |

Hasta la versión 0.128 una VM de 6 GB no levantaba VPP; desde la 0.129 lo levanta.

# Cuántas placas de red

**Una placa ya sirve, y así es como la mayoría de las personas conoce este producto:** una máquina virtual con una placa virtual. El dataplane se queda con el puerto y la dirección de gestión se va con él, a la interfaz que el dataplane mantiene emparejada con ella del lado de Linux. El equipo deja de ser alcanzado *junto al* dataplane y pasa a ser alcanzado *a través* de él, con la misma MAC, así que nada del otro lado del cable necesita volver a aprender.

**Dos placas es el formato de un appliance en el rack**, y la diferencia no es el rendimiento: es dónde queda la gestión. El equipo reclama todas las placas menos la que se indicó como red de gestión en la instalación, y nunca la última. Con dos y una gestión indicada, la gestión queda **junto al** dataplane: reiniciar el dataplane no tira su sesión. Con una sola, la gestión pasa **a través** del dataplane, y reiniciarlo (o reiniciar el equipo) tira la sesión también; el equipo vuelve a ser alcanzable cuando el dataplane arranca, sin que nadie escriba nada en la consola.

| Placas | Qué hace el equipo | Qué paga usted |
|--------|--------------------|----------------|
| 1      | entrega la placa al dataplane y lleva la dirección de gestión al par | reiniciar el dataplane tira la sesión de gestión hasta que vuelve |
| 2 o más, con gestión indicada en la instalación | se queda con todas menos la de gestión | nada           |
| 2 o más, con gestión `none` | se queda con todas; la dirección de gestión, si la hay, va al par de la placa que la tenía | lo mismo que el equipo de una placa |

## Placa agregada con el equipo encendido

Una placa que se agrega a la máquina con el equipo en ejecución (en una máquina virtual, una placa agregada por el hipervisor) reenvía **de inmediato**, sin reiniciar nada, si la regla del arranque la reclamaría. Entra con el nombre que le dio Linux, se configura en la VTY como cualquier otra, y `show interface` advierte que está en un modo provisorio. `system dataplane restart`, en la ventana que usted elija, pasa esa placa al modo definitivo: cuesta las sesiones de todos los suscriptores y algunos segundos sin reenviar, y la pantalla lo indica antes de actuar.

## La placa debe ser un dispositivo PCI

El dataplane toma el puerto por su dirección PCI. Una interfaz que **no** tiene dirección PCI no se puede entregar: `lo`, un bridge, un bond y un veth no la tienen. En ese caso el equipo escribe `no-pci` en el archivo del dataplane, arranca, enruta, responde - y no reenvía nada. El autotest de arranque lo indica en lugar de dejar que usted lo descubra por el contador detenido.

## El equipo lee la placa antes de escribir su configuración

El ajuste de arranque le pregunta **a la placa** cuántas colas tiene y cuál es su MTU máxima, en lugar de deducirlo del procesador. Antes pedía una cola por worker, y en una placa virtual, que tiene **una** cola, eso hacía que el dispositivo fuera rechazado: el equipo arrancaba dueño de una placa que no podía iniciar. El número de colas se corrige a partir de la placa.

La MTU también se lee y se **corrige**. Desde la 0.152.1 toda interfaz sin `mtu` comienza en **1500**, el valor predeterminado del equipo; antes comenzaba en los 9000 del propio VPP, y con eso el `tcp-mss auto` daba 8960 y no rebajaba nada en un camino de 1500. Una placa que no acepta ni siquiera el valor predeterminado rechaza el dispositivo: el puerto queda en error y no reenvía nada. Por eso, cuando alguna placa reclamada tiene un máximo por debajo de 1500, el equipo hace que las interfaces comiencen en el **menor máximo** entre las placas que reclama. El valor vale para todas: en un equipo con una placa de 1400 junto a una de 9000, la de 9000 también comienza en 1400, y `mtu <n>` en el bloque de la interfaz sube ese puerto después.

El informe de arranque indica lo que encontró, una línea por placa. En una máquina de ocho núcleos con una placa virtual `enp1s0` de máximo 1500:

```
# NIC queues, enp1s0: 1, and this box has 7 worker(s). Capped at 1: only that many workers receive packets, so expect a fraction of the forwarding this CPU could do.
# interfaces start at: 1500, this box's default. 'mtu <n>' under
```

Con una placa de máximo 1400, aparece su línea y el párrafo comienza en el máximo de la placa:

```
# NIC max MTU, enp1s0: 1400, below the box's default of 1500
```

seguida de un párrafo que comienza con `# interfaces start at: 1400` y explica por qué ese valor vale para todas las placas.

**Un equipo instalado antes de la 0.152.1 sigue en 9000.** La actualización escribe `mtu 9000` en toda interfaz de la configuración guardada que no tenía `mtu` y deja el archivo `/etc/prisma-routing/mtu-9000-kept`; con él, el ajuste de arranque no escribe ningún `default-mtu`, como antes, y el informe dice:

```
# interfaces start at: VPP's 9000, kept on a box installed before
```

**El límite se indica, no se aplica en silencio.** Una cola con siete workers significa un worker recibiendo paquetes, y eso es una fracción de la capacidad que tendría ese procesador: es información de dimensionamiento, y ocultar el recorte cambiaría un equipo que no arranca por un equipo lento sin explicación.

Una placa con colas de sobra recibe una línea corta, y una placa que soporta el valor predeterminado **no** recibe ninguna línea de MTU:

```
# NIC queues, enp1s0: 8, enough for 7 worker(s)
```

Y cuando el equipo no logra leer las colas de la placa, **lo dice**, porque es exactamente ese el estado en el que vivía el defecto:

```
# NIC queues, enp1s0: could not be read, so this asks for 7, one per worker. A card with fewer will refuse the device.
```

En ese caso vuelve a pedir una cola por worker, que es el número que fallaba. Un equipo a punto de rechazar su propia placa no puede tener la misma cara que un equipo sano.

Un equipo **sin** placa de dataplane no habla de ninguna cola: un conteo de colas no es un hecho sobre una máquina que no tiene placa para contar.

## IOMMU: con o sin, y qué cambia

Si hay IOMMU en el firmware, la placa va a `vfio-pci`, que pasa el dispositivo por la IOMMU: un defecto en el dataplane no puede escribir en memoria que el dispositivo nunca recibió. Sin IOMMU, `vfio-pci` carga y rechaza todo dispositivo, así que el equipo usa `uio_pci_generic`, que **no tiene esa protección**, y **lo indica en pantalla**:

```
bind: no IOMMU groups on this box, so vfio-pci cannot take a device.
      Using uio_pci_generic, which has no IOMMU protection.
```

La elección se hace donde es posible explicarla, y no se descubre como un bind que falla sin motivo aparente. Active la IOMMU en el firmware (`VT-d` en Intel, `AMD-Vi` en AMD) si la máquina la tiene: es una opción de firmware, no un ajuste del producto.

### Cuando la entrega de la placa falla, el consejo es el de **su** equipo

Si la placa no acepta el driver, el equipo indica en qué estado quedó, y el peor estado de todos, placa sin ningún driver, se indica por extenso:

```
bind: 0000:5e:00.0 did NOT bind to vfio-pci; it is on no driver at all now.
      The dataplane will start without it. 'dmesg' says why vfio-pci
      refused the device.
```

Después de eso viene el consejo, y es **diferente en los dos equipos**. En un equipo con IOMMU:

```
      This box has IOMMU groups, so the kernel command line is not the
      cause: vfio-pci is being offered a device it will not take.
      Read this, on the box:
        /sys/bus/pci/devices/0000:5e:00.0/iommu_group
      A device with no group of its own cannot go, and a group whose
      other members are still held by host drivers cannot either.
```

Y en un equipo sin IOMMU:

```
      This box has no IOMMU groups, which is why vfio-pci was not
      tried. uio_pci_generic needs a legacy INTx interrupt, and a
      device that has only MSI-X is refused. Enabling an IOMMU in the
      firmware and on the kernel command line is what makes vfio-pci
      available instead.
```

Durante un tiempo los dos equipos recibían la misma frase (*"en un equipo con IOMMU la causa suele ser que falta* `*intel_iommu=on*` *en la línea de comandos"*), y era falsa en ambos, en direcciones opuestas. En el equipo con IOMMU, el parámetro **ya estaba** allí, y se mandaba al operador a revisar una línea de comandos que estaba correcta, en el único mensaje que recibe cuando el appliance arranca sin reenviar. En el equipo sin IOMMU la frase hablaba de otra máquina, y el parámetro que cita no habría ayudado: ese driver no usa ninguna IOMMU.

# El kernel, y el hardware que reconoce

El kernel del equipo es el de Prisma Routing: el mismo código y la misma configuración del kernel de Debian, recompilados, y `uname -r` termina en `-prisma`. Quedan **fuera** las clases de módulos que un router no usa: sonido, Wi-Fi, Bluetooth, NFC, captura de video, joystick, pantalla táctil, radioaficionados, CAN, 802.15.4, módem celular, FireWire, sensores industriales, tarjetas de video AMD y NVIDIA dedicadas y los drivers experimentales (*staging*).

**Toda placa de red, todo controlador de disco y todo driver de virtualización,** `**vfio**` **y** `**uio**` **se mantienen.** Una máquina cuyo hardware de red y de disco reconoce Debian 12 se reconoce aquí. Un kernel nuevo, incluida una corrección de seguridad, llega **en el medio de instalación** de una versión nueva, no por `apt` ni por el paquete de actualización: el paquete reemplaza los archivos del producto y no trae kernel. En un equipo ya en servicio, eso significa reinstalar desde el medio, con lo que [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) dice sobre lo que borra la reinstalación.

# Si el equipo va a recibir la tabla BGP completa

6 GB es el piso de un equipo que **no** carga la tabla completa. Al recibir una tabla IPv4 completa de un tránsito, el enrutamiento por sí solo pasa a ocupar cerca de **1,4 GB** de RAM. Medido con una sesión y un millón de prefijos: `bgpd` quedó con \~840 MB y `zebra` con \~550 MB, contra 37 MB sumados en un equipo que solo recibe la ruta predeterminada. Cada tránsito adicional con tabla completa vuelve a sumar, e IPv6 suma encima.

| Escenario de peering | RAM solo para el enrutamiento | Piso recomendado de la máquina |
|----------------------|------------------------------:|-------------------------------:|
| Solo ruta predeterminada | \~40 MB                       | 6 GB                           |
| Una tabla IPv4 completa | \~1,4 GB                      | 16 GB                          |
| Dos tránsitos con tabla completa, más IPv6 | más que eso                   | 32 GB                          |

El dataplane reserva la mayor parte de la RAM en hugepages y, sin ajuste, deja `máx(2, RAM/4)` GB para todo lo demás; `system memory control-plane <GB>` cambia ese número (sección *Memoria por rol*). En un equipo de 6 GB eso son 2 GB, y una tabla completa por sí sola ya ocupa casi todo; por eso 8 GB ya es justo y 16 GB es el número sensato.


:::info
**No existe un límite de memoria configurado para el enrutamiento, y es deliberado.** Un límite estrecho no hace más lento a BGP: mata a `bgpd` en medio de la convergencia, el servicio se reinicia cinco segundos después, converge de nuevo y vuelve a morir. Quien protege el equipo es el otro lado: el dataplane está fuera de la elección del OOM killer, de modo que, si falta memoria, lo que elige el kernel es el propio proceso de enrutamiento que creció, y el equipo sigue reenviando con lo que ya aprendió. El self-test de arranque indica en pantalla si esa protección está vigente.

:::

Las cuentas más largas tienen página propia:

| Página | Qué trae |
|--------|----------|
| [Núcleos y memoria: lo que usa el dataplane](/s/wiki/doc/nucleos-y-memoria-lo-que-usa-el-dataplane-qU0EygjW10) | los núcleos y la memoria del dataplane, por estructura |
| [Direcciones públicas, volumen de log y el segmento de contadores](/s/wiki/doc/direcciones-publicas-volumen-de-log-y-el-segmento-de-contadores-16goPreSnQ) | la cuenta de direcciones públicas, el volumen de log y el segmento de contadores |

# Cómo verificar

Después de instalar, en la consola:

* el self-test reporta RAM, conjunto de instrucciones, VPP, contadores de reinicio, estado del tuning, FRR y pools configurados;
* también verifica **los núcleos**: si el dataplane está en los núcleos que nombra su plan y si el kernel está aislando esos núcleos, e indica cuántos quedaron para el plano de control;
* **distingue advertencia de falla** y siempre sale con código cero, porque un diagnóstico no puede tirar el arranque;
* el contador de reinicios importa más de lo que parece: un servicio en bucle puede estar "activo" en el instante en que usted lo mira, y solo `NRestarts` cuenta la historia.


:::success
Self-test diciendo listo, sin advertencia de instrucción ausente y sin contador de reinicios subiendo: la máquina está dimensionada para lo que usted le pidió.

:::

# Vea también

* [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ): la configuración después de que el hardware está correcto
* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA): dónde se eligen el `block-size` y el modo
* [Ampliar la capacidad sin tirar suscriptores](/s/wiki-es/doc/ampliar-la-capacidad-sin-tirar-suscriptores-eHEJEg47aX): cuando cambie la cuenta anterior
