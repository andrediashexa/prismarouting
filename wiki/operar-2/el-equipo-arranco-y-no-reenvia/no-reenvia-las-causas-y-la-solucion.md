# No reenvía: las causas y la solución

Esta página lista las causas conocidas de un equipo que no reenvía, con la solución de cada una.

# Resumen

| Síntoma | Causa | Qué hacer |
|---------|-------|-----------|
| primer arranque, o `requested and NOT in effect:` con regla de hugepages | falta la reserva de hugepages | reinicie; en VM, revise la memoria |
| puerto en `error`, autotest con `its driver refused to start:` | el driver rechazó el puerto, normalmente por MTU | baje el `mtu` de esa interfaz |
| `[FAIL] the dataplane has no interface, and one is named` | la placa se entregó y no fue tomada | vea el driver en la línea siguiente |
| una placa ixgbe desaparece de `show hardware` | el kernel rechazó el módulo SFP+ | `unsupported-sfp allow` y reinicie |
| el nombre configurado no recibió placa | nombre equivocado | verifique en `show hardware` y nombre de nuevo |
| líneas de la configuración en espera | una placa guardada no estaba en el arranque | `show configuration pending` |

# Hugepages

El dataplane necesita memoria reservada en páginas grandes: de 1 GB cuando la CPU ofrece ese tamaño, de 2 MB cuando no lo ofrece. Este es el caso de muchas máquinas virtuales con el modelo de CPU predeterminado del hipervisor. El ajuste elige el tamaño solo y graba la reserva para el próximo arranque.

* En el primer arranque la reserva todavía no existe: reinicie.
* Si el autotest dice `requested and NOT in effect:` con una regla de hugepages, el kernel no hizo la reserva pedida. La línea de abajo dice qué hacer.
* En una máquina virtual, revise la memoria asignada a la máquina: 8 GB es el mínimo a usar. Una máquina de 6 GB no levantó el dataplane.
* Si el archivo del motivo termina en `rte_eal_init failed: Cannot allocate memory (12)` o en `Invalid argument (22)` en un equipo con páginas de 2 MB, es el defecto corregido en las versiones 0.119 y 0.120: lleve el equipo a una versión actual.

# Una placa que el driver rechazó

El puerto aparece en `show interface` en estado `error`, y el autotest dice `the dataplane holds interface(s) its driver refused to start:`. Todo lo demás (driver, par con el Linux, dirección) parece correcto, y el puerto no pasa paquetes.

* La causa conocida es la **MTU** (el tamaño máximo de paquete). El equipo inicia cada puerto con la menor MTU máxima entre las placas que tomó. Un puerto en `error` después de configurar un `mtu` es un valor que la placa no soporta. Baje el `mtu` de esa interfaz.
* El motivo del driver queda en el journal del dataplane; `show interface` y el autotest indican dónde.

# Una placa entregada y no tomada

El autotest dice `[FAIL] the dataplane has no interface, and one is named`, y la línea siguiente dice la situación:

| La línea siguiente dice | Qué significa |
|-------------------------|---------------|
| que está en un driver que usa el DPDK | la entrega se hizo; el motivo está en el journal del dataplane |
| que está en un driver del kernel | el DPDK no logra tomar la placa a través de él |
| que ningún driver está ligado a ella | la placa quedó sin dueño |
| que no está cargado ningún driver que use el DPDK | ni `vfio-pci`, ni `uio_pci_generic`, ni `igb_uio` |

En un equipo que toma varias placas, una placa que no se pudo entregar queda afuera, y el dataplane arranca con las demás.

# Una placa ixgbe que el kernel rechazó por el módulo SFP+

La placa no aparece en `show hardware`, y el journal del arranque (`journalctl -b | grep ixgbe`) dice `unsupported SFP+ or QSFP module type was detected`. El driver rechazó el módulo, no la placa.

Active `unsupported-sfp allow` en `system` > `hardware` y reinicie el equipo. Vea [Enrutamiento, SSH, usuarios y SNMP](/s/wiki-es/doc/enrutamiento-ssh-usuarios-y-snmp-aAKbYtvEg3).

# La placa nombrada no existe

Si `show interface` dice que el nombre configurado no recibió placa, verifique el nombre en `show hardware` y [nómbrela de nuevo](/s/wiki-es/doc/no-reenvia-nombrar-la-placa-y-reiniciar-el-dataplane-oYpVPkArOD).

# Una placa que usa la configuración guardada no estaba en el arranque

El equipo no rechaza la configuración entera por eso. Aplica todo lo demás, deja afuera lo que depende de esa placa (su bloque, las subinterfaces, lo que la nombra en el enrutamiento) y lo dice en la consola.

* `show configuration pending` muestra lo que está en espera.
* Mientras haya algo pendiente, `save` se rechaza, para que el archivo no pierda esas líneas.
* Cuando la placa aparece, el equipo aplica solo lo que faltaba.
* `clear configuration pending` es usted renunciando a ella.

# Próximo paso

[No reenvía: nombrar la placa y reiniciar el dataplane](/s/wiki-es/doc/no-reenvia-nombrar-la-placa-y-reiniciar-el-dataplane-oYpVPkArOD)
