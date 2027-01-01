# Servicios: volver a las units sin contenedores

Esta página muestra cómo quitar los contenedores y volver a las units `vpp.service` y `frr.service`. Son dos comandos, y el equipo sigue respondiendo por la placa después de ellos.

# Los comandos

```sh
systemctl disable --now prisma-routing-containers.service
systemctl enable --now vpp.service frr.service
```

El primero apaga los contenedores; el segundo enciende las units. Los tres no pueden correr juntos, porque se disputan los mismos sockets, las mismas hugepages y la misma placa.

# Por qué confiar en este camino

Estos dos comandos se recorren en cada release, en un equipo realmente instalado, que después se verifica: vuelve a responder por la placa y vuelve a aplicar la configuración guardada en el arranque. Un camino de vuelta que nadie recorrió no es un camino de vuelta.

# Cómo saber si salió bien

El equipo responde por la placa y, en el siguiente arranque, aplica la configuración guardada. En las units, `prisma-routing.service` también espera a que el dataplane acepte comandos antes de aplicar (vea [cuando el dataplane se rinde o tarda](/s/wiki-es/doc/servicios-cuando-el-dataplane-se-rinde-o-tarda-jEFAaaLR5K)).

# Próximo paso

[Autotest: las colas de recepción](/s/wiki-es/doc/autotest-las-colas-de-recepcion-V36mFmAtER)
