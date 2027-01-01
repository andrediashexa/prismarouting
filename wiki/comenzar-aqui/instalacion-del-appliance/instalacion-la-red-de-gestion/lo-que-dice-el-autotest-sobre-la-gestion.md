# Lo que dice el autotest sobre la gestión

Esta página explica cada línea que el autotest de arranque escribe sobre la red de gestión. Lee **el mismo archivo** que escribió el instalador, en cada arranque, y cuenta qué pasó con él.

| Línea en el autotest | Significado |
|----------------------|-------------|
| `[ ok ] managed on enp1s0 (dhcp)` | Con la dirección y la ruta impresas debajo |
| `[warn] enp1s0 is up with no default route` | Tiene dirección, no tiene ruta predeterminada, y no se pidió ningún gateway |
| `[FAIL] ... has an address and no default route` | **El gateway respondido no funcionó.** La línea nombra el gateway que no entró |
| `[FAIL] ... has no address` | DHCP sin respuesta, o `ifup` falló |
| `[FAIL] management network: this box has no card called enp1s0` | La placa de la instalación ya no está en el equipo. Enumera las que están |
| `[FAIL] no management network: nothing was ever written for one` | Medio hasta la 0.72.0. La línea trae los comandos que lo resuelven desde esa consola |
| `[info] no management network was asked for at install time` | Respondió `none`, y el equipo de verdad está solo en la consola |
| `[warn] no management network was asked for, and this box is on one anyway` | Respondió `none`, pero Linux tiene una placa con dirección, y es una placa que el dataplane reclama en el próximo arranque |


:::success
**La dirección se imprime en cada arranque.** Esa es la mitad del motivo por el que DHCP puede ser el valor predeterminado: un equipo cuya dirección nadie eligió igual le dice, a quien está de pie frente a la consola serie, a dónde hacer `ssh`.

:::

# Próximo paso

[Medio antiguo con clave de SSH](/s/wiki-es/doc/medio-antiguo-con-clave-de-ssh-mOclveXqK5)
