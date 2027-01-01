# El kernel y el hardware que reconoce

Esta página dice qué hardware reconoce el kernel del equipo y cómo se actualiza.


:::info
**En pocas palabras:** si Debian 12 reconoce la red y el disco de su máquina, el equipo también los reconoce. Un kernel nuevo llega con el medio de instalación, no con el paquete de actualización.

:::

# Qué queda adentro y qué queda afuera

El kernel del equipo es el de Prisma Routing: el mismo código y la misma configuración del kernel de Debian, recompilados. `uname -r` termina en `-prisma`.

**Quedan afuera** las clases de módulo que un router no usa: sonido, Wi-Fi, Bluetooth, NFC, captura de video, joystick, pantalla táctil, radioaficionado, CAN, 802.15.4, módem celular, FireWire, sensores industriales, tarjetas de video AMD y NVIDIA dedicadas y los drivers experimentales (*staging*).

**Se mantienen** toda placa de red, todo controlador de disco y todo driver de virtualización, `vfio` y `uio`. Una máquina cuyo hardware de red y de disco reconoce Debian 12 se reconoce aquí.

# Cómo se actualiza el kernel

Un kernel nuevo, incluso una corrección de seguridad, llega **en el medio de instalación** de una versión nueva. No viene por `apt` ni por el paquete de actualización: el paquete cambia los archivos del producto y no trae kernel.


:::warning
En un equipo que ya está en servicio, cambiar el kernel significa reinstalar desde el medio. Lea antes lo que dice [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) sobre lo que borra la reinstalación.

:::

# Cómo saber si salió bien

`uname -r`, en un shell del equipo, termina en `-prisma`.

# Ver también

* Vuelva a [Dimensionamiento y requisitos](/s/wiki-es/doc/dimensionamiento-y-requisitos-FuEOaBC4vd)
