# No reenvía: nombrar la placa y reiniciar el dataplane

Después de corregir la causa, falta decir qué placa debe tomar el dataplane (si corresponde) y hacer que vuelva a arrancar. Esta página muestra los dos pasos.


:::warning
**Reiniciar el dataplane corta el reenvío hasta que vuelva.** Todo suscriptor pierde su bloque de puertos y las sesiones abiertas; los bloques se asignan de nuevo a medida que vuelve el tráfico. Y el dataplane vuelve con la configuración **guardada**: ejecute `save` antes, o lo que se aplicó con `commit` y no se guardó no vuelve.

:::

# 1. Diga qué placa debe tomar el dataplane

```
configure
 system
  dataplane
   interface <nome>
 commit
```

* Un nombre que el equipo no tiene se rechaza, y el rechazo lista los que sí tiene.
* El `commit` graba la elección y recalcula el ajuste, pero **no** entrega la placa. La pantalla dice `NOT IN EFFECT YET` y explica lo que la entrega va a cortar.

# 2. Haga que el dataplane vuelva a arrancar

Use una de las dos formas. Las dos piden `root` o una cuenta con `operator`.

```
system dataplane restart
```

o

```
system reboot
```

`system dataplane restart`:


1. devuelve todas las placas al Linux;
2. recalcula el ajuste;
3. vuelve a tomar las placas;
4. levanta el dataplane con la configuración **guardada**.

Una placa que el vigilante había devuelto se vuelve a tomar aquí o en el próximo arranque.

# Cómo saber si salió bien

```
show interface
show hardware
```


:::success
`show interface` lista la placa con el estado `up`, y no la frase `the dataplane has no interface to forward on`; `show hardware` dice que el dataplane tiene la placa. En el arranque siguiente, el autotest muestra `[ ok ]` en la línea de la placa, `[ ok ] every tuning rule this box can read back is in effect` y ningún `[FAIL]`.

:::

# Ver también

* [El equipo arrancó y no reenvía](/s/wiki-es/doc/el-equipo-arranco-y-no-reenvia-DtycFpWiAw)
