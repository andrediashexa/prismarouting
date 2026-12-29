# VM de Proxmox, paso 6: instalar Prisma en la VM

Con la VM armada, llega la hora de instalar. Como en un servidor físico, el equipo necesita reiniciar **dos** veces.

# 1. Instale

Encienda la VM, abra la consola en Proxmox y escriba `install`. En la pregunta de la **placa de gestión**, elija la placa virtio de `net0`. Las preguntas están explicadas en [Instalación del appliance](/s/wiki-es/doc/instalacion-del-appliance-MgWUcARKzM).

Después, quite la ISO de la VM:

```
qm set <vmid> --ide2 none
```

# 2. Reinicie una vez más

```
prisma> system reboot
```


:::warning
**¿Por qué dos arranques?** En el primero, el equipo estudia la VM y calcula el mejor ajuste. Solo vale desde el arranque siguiente. No pruebe rendimiento antes de eso.

:::

# Cómo saber si salió bien

Los mensajes del arranque, en la consola, no tienen ninguna línea `[FAIL]`, y usted puede entrar con la contraseña definida en la instalación.

# Próximo paso

[Paso 7: fijar los núcleos](/s/wiki-es/doc/vm-de-proxmox-paso-7-fijar-los-nucleos-8VTJmUU36i)
