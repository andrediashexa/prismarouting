# No reenvía: show interface y show hardware

Dos pantallas muestran lo que tiene el equipo: `show interface` dice lo que tiene el dataplane, y `show hardware` dice lo que tiene el Linux. Esta página explica cómo leerlas cuando el equipo no reenvía.

# 2. Lo que tiene el dataplane: `show interface`

```
show interface
```

Si el dataplane no tiene ningún puerto además de su puerto interno, la pantalla empieza con `the dataplane has no interface to forward on:`, seguido del motivo. El motivo se lee de los mismos archivos que lee el autotest:

| Motivo | Qué hacer |
|--------|-----------|
| `DPDK is off until hugepages exist, so no NIC can be claimed yet.` | primer arranque: reinicie |
| `the dataplane is off on the installation medium, and a reboot does not change that: nothing here survives one.` | usted está en el medio de instalación: `install` coloca Prisma Routing en un disco |
| `no interface was named, so VPP was given no NIC.` | [nombre la placa](/s/wiki-es/doc/no-reenvia-nombrar-la-placa-y-reiniciar-el-dataplane-oYpVPkArOD) |
| `'<nome>' was named and VPP was given no NIC.` | la placa nombrada no existe, no tiene dirección PCI, o lleva la ruta predeterminada y no fue posible leer de ella el camino de vuelta. Verifique el nombre en `show hardware` |
| `'<endereço PCI>' is named in the startup configuration and the dataplane does not have it.` | la placa se entregó y el dataplane no la tiene; las líneas de abajo dicen el driver. Vea [las causas](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d) |

Si el puerto aparece, mire su estado:

* `error` es un puerto que el driver de la placa se negó a iniciar. Vea [las causas](/s/wiki-es/doc/no-reenvia-las-causas-y-la-solucion-hx9kWCIm4d).
* Una placa instalada con el equipo encendido aparece con la nota de que reenvía por AF_XDP hasta que el dataplane se reinicie. **AF_XDP** es un camino más lento, que pasa por el kernel del Linux.

# 3. Lo que tiene el Linux: `show hardware`

```
show hardware
```

La pantalla lista las placas **tal como las tiene el Linux**: nombre, dirección PCI, driver, estado del enlace y velocidad, con la MAC y lo que ocurre con cada placa cuando se entregue al dataplane. La placa que lleva la ruta predeterminada viene marcada con `*** carries the DEFAULT ROUTE ***`.

* **Antes de la lista**, la pantalla dice lo que el dataplane ya tiene. Una placa que el dataplane tomó ya no aparece para el Linux y, por eso, no está en la lista. Si el dataplane no tiene nada, repite el motivo de `show interface`.
* **Al final**, dice qué placas tomó el equipo por su cuenta, cuál reservó para el Linux, y cuál está esperando el próximo arranque.

Es aquí donde se verifica si la placa existe para el Linux. Una placa que no aparece ni aquí ni en el dataplane no existe para este equipo: revise la máquina virtual o el slot.

# Próximo paso

[No reenvía: el dataplane se rindió](/s/wiki-es/doc/no-reenvia-el-dataplane-se-rindio-KCPqtGcElH)
