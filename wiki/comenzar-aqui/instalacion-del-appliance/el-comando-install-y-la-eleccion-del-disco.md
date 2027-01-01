# El comando install y la elección del disco

Esta página muestra el arranque desde el medio, el comando `install` y cómo el instalador lo protege de borrar el disco equivocado.

# 1. Arranque desde la ISO

La consola cae directamente en la VTY (la línea de comandos del equipo), justo debajo del nombre del producto:

```
Prisma Routing VTY <versão>
'?' for help, TAB to complete, 'configure' to edit, 'exit' to leave.

This is the installation medium: nothing here survives a reboot.
Type 'install' to install Prisma Routing onto a disk.

prisma> install
```

**Consola serie o monitor, da igual.** El menú de GRUB aparece en el video y en el puerto serie (ttyS0, 115200 8N1). Toda entrada arranca con `console=tty0 console=ttyS0,115200`, las mismas palabras que recibe el equipo instalado.

* El informe del self-test y una instalación desatendida salen por el puerto serie.
* El monitor sigue mostrando los mensajes del kernel y la VTY en tty1.
* Hasta la 0.152.x el medio no tenía ningún `console=`, y una máquina a la que solo se accedía por el puerto serie quedaba muda hasta que alguien editara la línea de GRUB a mano.


:::info
**En una máquina virtual, el agente del hipervisor ya viene instalado.** Desde la 0.156.0 el medio instala `qemu-guest-agent`, porque la mayoría de los equipos funciona como VM en un Proxmox u otro KVM. Con el canal del agente activado en la VM (`agent: 1` en Proxmox), el hipervisor puede apagar el equipo a través de él, congelar el disco para un backup y mostrar sus direcciones. El agente solo arranca cuando ese canal existe, así que en un servidor físico nada cambia.

Un equipo instalado con un medio anterior y llevado a la versión nueva con `system upgrade` **no** lo recibe, porque el paquete de actualización no trae paquetes del sistema. Instálelo con `apt-get install qemu-guest-agent` en un shell de administrador (`start shell`).

:::

El comando `install` existe en la VTY **solo cuando la máquina se está ejecutando desde el medio**. En un appliance ya instalado no está en el árbol de comandos y el instalador se niega a ejecutarse. Un comando que sobrescribe el disco no debe quedar a un TAB de distancia de `interface` en un router en producción.

# 2. Elija el disco

Los discos aparecen en una lista con letras, **el más grande primero**, con tamaño y modelo. El valor predeterminado (Enter) es el más grande, porque es el disco que alguien puso en la máquina para alojar el sistema. El pendrive de 32 GB usado para arrancar no lo es.

```
Disks on this machine:
  a) /dev/sdb         932G  WD Black 1TB   <- default, the largest
  b) /dev/sda          32G  KINGSTON SA400

Install onto which disk (letter, or a device path) [a]:
```

Dos garantías:

* **El medio desde el que arrancó el sistema nunca aparece en la lista.** Es justamente el disco que elige alguien con prisa, y sobrescribirlo falla a mitad de camino y deja los dos sistemas inutilizables.
* **Se sigue aceptando una ruta de dispositivo.** Los scripts tienen rutas y las personas tienen costumbres.

# 3. Responda las preguntas

El instalador pregunta hostname, zona horaria, volumen de log, espejo, red de gestión y contraseña de root. Cada una está en [Lo que pregunta el instalador](/s/wiki-es/doc/lo-que-pregunta-el-instalador-7aqVcne8ue).

# 4. Confirme con `yes`

La confirmación repite el disco con tamaño y modelo, y se responde con la palabra `yes`:

```
  About to ERASE /dev/sdb  932G WD Black 1TB
  Everything on it is lost. This cannot be undone.
  Type 'yes' to install:
```


:::warning
Un Enter vacío no es respuesta. `y` tampoco. **Un disco no se puede destruir manteniendo presionada la tecla Enter.**

:::

Después de que el instalador escribe en el disco, reinicie la máquina sin el medio.

# Próximo paso

[Lo que pregunta el instalador](/s/wiki-es/doc/lo-que-pregunta-el-instalador-7aqVcne8ue)
