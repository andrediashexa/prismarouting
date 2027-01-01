# Placa sin driver en DPDK

Esta página explica los avisos que aparecen cuando una placa no tiene driver en DPDK. **DPDK** es el conjunto de drivers rápidos que usa el dataplane para hablar directo con la placa, sin pasar por Linux.

No toda placa tiene driver en DPDK. Los puertos onboard de muchos servidores no lo tienen: los del HP DL360 Gen9 (Broadcom BCM5719), por ejemplo. Intel X520, X710 e i350 sí lo tienen.


:::info
**En pocas palabras:** la placa sin driver funciona de todos modos, con el driver de Linux, pero más lento. Para suscriptores, use una placa con driver en DPDK.

:::

# Los avisos

Prisma avisa en el login, en `show interface` y en `show hardware`:

| Aviso | Qué significa |
|-------|---------------|
| `NOT LOADED BY DPDK` | El puerto reenvía, pero sin la capacidad de conmutación de DPDK. El procesador copia cada paquete. Sirve para pruebas, gestión y poco tráfico. |
| `NOT IN THE DATAPLANE (VPP)` | El puerto no conmuta ni enruta nada. Solo lo tiene Linux. |

La placa por donde se accede al equipo sigue en Linux.

# Otros dos casos

* **DPDK tiene driver, pero no logra iniciar la placa.** El aviso dice `which could not start it`. El equipo le devuelve la placa al driver de Linux y sigue funcionando. La causa puede ser el firmware de la placa o, en servidores HP ProLiant, una reserva de memoria del propio servidor. `system dataplane restart` vuelve a intentarlo por DPDK.
* **Ni Linux tiene driver.** La placa no se convierte en interfaz, y el aviso la muestra por la dirección PCI.

# Ver también

* [Verificar qué placa tomó el dataplane](/s/wiki-es/doc/verificar-que-placa-tomo-el-dataplane-EOSYYL2f66)
* Vuelva a [La placa del dataplane](/s/wiki-es/doc/la-placa-del-dataplane-cual-reclama-el-equipo-y-como-elegir-dDI6jJlUHT)
