# VM: apagar y el agente de QEMU

Esta página explica cómo apagar la VM sin perder registros, y qué agrega el agente de QEMU.

# El botón Shutdown del hipervisor

El *Shutdown* del hipervisor envía el botón de encendido (ACPI). El equipo se apaga limpiamente: cierra los bloques en el log de retención y detiene los servicios antes de apagarse. Medido en un Proxmox: 41 segundos, dentro del tiempo que el hipervisor espera antes de forzar.


:::warning
**Hasta la versión 0.139.0 el equipo ignoraba ese botón.** En un equipo con esa versión o anterior, el *Shutdown* del hipervisor no hace nada. El apagado forzado que viene después equivale a desconectar el cable de alimentación: los bloques que el dataplane está reteniendo no se cierran en el log de retención. Actualice el equipo, o apáguelo por la VTY.

:::

# El agente de QEMU

El **agente de QEMU** es un pequeño servicio dentro de la VM que conversa con el hipervisor. Desde la 0.156.0 la instalación trae `qemu-guest-agent`. Con el canal del agente habilitado en la VM (`agent: 1` en Proxmox), el hipervisor:

* apaga el equipo a través del agente;
* congela el disco antes de un backup;
* muestra las direcciones del equipo en el panel.

El agente solo corre cuando ese canal existe.


:::info
Un equipo instalado con un medio anterior y actualizado con `system upgrade` no recibe el agente, porque el paquete de actualización no trae paquetes del sistema. Instálelo desde una shell de administrador con `apt-get install qemu-guest-agent`.

:::

# Apagar por la VTY

Apague o reinicie por la VTY (la línea de comandos del equipo). Indica el costo antes de actuar y cierra los bloques en el camino:

```
system shutdown
```

```
system reboot
```

# Próximo paso

[VM: la afinación que sugiere el equipo](/s/wiki-es/doc/vm-la-afinacion-que-sugiere-el-equipo-HtQj0WnvgC)
