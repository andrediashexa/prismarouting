# El kernel del equipo

Esta página dice de dónde viene el kernel del equipo, qué quedó afuera de él y cómo llega a un equipo instalado.


:::info
**En pocas palabras:** es el kernel de Debian 12, recompilado por Prisma Routing sin los módulos que un enrutador no usa. Solo cambia con una **instalación nueva**: el `system upgrade` no trae kernel.

:::

# Qué es

El kernel del equipo es **el de Debian, recompilado por Prisma Routing**: el mismo código fuente, con los parches y la configuración de Debian. Cambia el nombre y salen los módulos que un enrutador no usa.

|     |     |
|-----|-----|
| Base | El paquete fuente `linux` de Debian 12 (6.1.190 en la versión actual) |
| Cómo aparece | `uname -r` termina en `-prisma` |
| Qué queda afuera | Sonido, Wi-Fi, Bluetooth, NFC, captura de video y TV, joysticks, tabletas digitalizadoras, pantallas táctiles, radioaficionado, CAN, 802.15.4, módems celulares, FireWire, sensores industriales, placas de video dedicadas AMD y NVIDIA, y los drivers en etapa experimental |
| Qué queda **siempre** | Todo driver de placa de red, de almacenamiento, virtio, vfio, uio, InfiniBand/RDMA y de hipervisor. El kernel no se genera si falta cualquiera de esos módulos que trae Debian |

# Leer la versión

En un shell del sistema:

```
uname -r
```

La respuesta es la versión del kernel seguida de `-prisma`, por ejemplo `6.1.190-prisma`.

# Cómo se actualiza el kernel


:::info
**Un kernel nuevo solo llega con una instalación nueva.** El paquete de actualización (`system upgrade`) no trae kernel: el equipo actualizado sigue con el kernel del medio desde el que se instaló.

:::

* Las correcciones de seguridad del kernel de Debian llegan cuando un medio nuevo las trae.
* La propia liberación de una versión se rechaza si su kernel ya fue reemplazado por Debian.
* `apt` no vuelve a traer el kernel de Debian junto a este.

# Ver también

* [Qué se ejecuta en el equipo](/s/wiki-es/doc/que-se-ejecuta-en-el-equipo-CKrjZRwjfW) — la visión general
* [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM) — el medio de instalación que trae el kernel
* [Llevar el equipo a una versión nueva](/s/wiki-es/doc/llevar-el-equipo-a-una-version-nueva-m1PIajBXEF) — lo que trae y lo que no trae el paquete de actualización
