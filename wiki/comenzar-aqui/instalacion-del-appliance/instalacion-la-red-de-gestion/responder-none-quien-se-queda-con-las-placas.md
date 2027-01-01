# Responder none: quién se queda con las placas

Esta página explica qué pasa cuando usted responde `none` a la pregunta de la red de gestión, y cómo guardar una placa para Linux después de la instalación.

# `none` también es una respuesta, y se graba

Sin ese registro, un equipo cuyo operador eligió no tener red de gestión y un equipo instalado con un medio que nunca preguntó serían el mismo equipo en el disco. Y uno de los dos necesita ser avisado en cada arranque, mientras que el otro no.

# `none` decide quién se queda con las placas

La reserva que impide que el dataplane tome una placa **es** esta respuesta. Sin ella, nada está reservado para Linux. Una placa que nada reserva es una placa que el dataplane reclama en el próximo arranque: todas, incluida la que usted está usando para administrar el equipo.

El equipo no se pierde. La dirección pasa al par que el dataplane mantiene para esa placa, y al equipo se llega **a través** del dataplane en lugar de al lado de él. Pero es un cambio de camino que nadie pidió, y el autotest lo avisa en cada arranque mientras siga siendo así:

```
no management network was asked for, and this box is on one anyway
```

# Guardar una placa para Linux después

Hay dos caminos.

## Por el shell

Escriba la estrofa que el instalador habría escrito, en un shell de administrador (`start shell`), y reinicie el equipo:

```
F=/etc/network/interfaces.d/prisma-routing
echo "auto enp2s0" >> $F
echo "iface enp2s0 inet dhcp" >> $F
```

Una dirección estática lleva `inet static` y una línea `address`.

## Por la VTY, sin shell

Nombre la placa de los suscriptores en `system` > `dataplane` > `interface <placa>`. El dataplane pasa a reclamar solo esa, y las demás quedan para Linux. Vea [Primeros pasos](/s/wiki-es/doc/primeros-pasos-1atRsTUyKZ).


:::info
En los dos caminos la placa solo cambia de dueño en el reinicio siguiente.

:::

# Próximo paso

[Lo que dice el autotest sobre la gestión](/s/wiki-es/doc/lo-que-dice-el-autotest-sobre-la-gestion-ZCqkQMZ6mP)
