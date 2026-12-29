# VM de Proxmox, paso 8: verificar y errores comunes

La verificación final: confirma que cada paso anterior funcionó y, si algo quedó atrás, dice dónde corregirlo.

# Verifique

**En el equipo:**

| Comando | Qué debe ver |
|---------|--------------|
| mensajes del arranque | ninguna línea `[FAIL]` |
| `show hardware` | la placa de tráfico con el driver `vfio-pci` |
| `show system tuning advice` | steal por debajo de 1% y ningún aviso |

**En el host:**

| Comando | Qué debe ver |
|---------|--------------|
| `qm config <vmid>` | `cpu: host`, `balloon: 0`, `hugepages: 1024` |
| `numastat -p $(cat /var/run/qemu-server/<vmid>.pid)` | toda la memoria de la VM en el nodo de la placa |

# Errores comunes

| Síntoma | Causa probable |
|---------|----------------|
| el reenvío no arranca | tipo de CPU `qemu64`, sin SSE4.2: use `cpu: host` |
| el equipo usa páginas de 2 MB, no de 1 GB | tipo de CPU por defecto de Proxmox: use `cpu: host` |
| la VF no aparece en `show interface` | falta la IOMMU virtual (`viommu=intel`) |
| el par activo/standby no cambia bien | VF sin `trust on` y `spoofchk off` |
| un worker siempre más lento | núcleos sin fijar, u otra VM en los mismos núcleos |
| rendimiento bajo con virtio | placa con una sola cola: use `queues` igual al número de workers |
| alta disponibilidad por migración en caliente | no funciona con placa entregada: use un [par activo/standby](/s/wiki-es/doc/alta-disponibilidad-bjNhRjSh49) en dos hosts |

Listo. El próximo paso es configurar: [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).
