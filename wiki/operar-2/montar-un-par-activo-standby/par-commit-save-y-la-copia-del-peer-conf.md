# Par: commit, save y la copia del peer.conf

Esta página aplica la configuración del par y hace que cada equipo conozca la configuración del otro, para que puedan verificarse entre sí.

# 3. `commit`, y lo que rechaza el `commit check`

Antes del `commit`, ejecute `commit check` para verificar la candidata. Dos rechazos son específicos de `vrrp`, y los dos salen ya en el `check`, no en medio de la aplicación.

Un router virtual sin dirección:

```
error: interface enp1s0: vrrp 1 has no address
    a virtual router with nothing to stand for would elect a master that
    answers for nothing
```

Un `track` que apunta a una interfaz que el equipo no tiene:

```
error: interface enp1s0: vrrp 1: no interface enp5s0
    the dataplane does not have the interface this virtual router was told to
    track
```

Y `vrrp` en una interfaz que el equipo no tiene se rechaza con las mismas palabras que cualquier otra línea en una interfaz inexistente. Corrija y ejecute `commit`.


:::warning
**Cambiar un router virtual que ya existe cuesta dos elecciones.** El router no se edita en su lugar: el equipo lo borra y lo vuelve a crear. Si tiene la dirección de servicio, el compañero asume durante la reconstrucción, y el `preempt` la devuelve enseguida. El equipo avisa antes de aplicar:

```
  changing vrrp 1 on enp1s0 restarts it: this box stops advertising while it is
  rebuilt, the peer takes the address, and preempt hands it back - two
  elections, a few seconds apart
```

Las conexiones en curso se caen en las dos conmutaciones. Crear un router nuevo no cuesta nada; cambiar cualquier campo de uno existente es un cambio de ventana de mantenimiento.

:::

# 4. `save` en cada equipo, y la copia al otro


1. **Guarde en los dos equipos.** `commit` hace que valga ahora; `save` hace que sobreviva al arranque.

   ```
   save
   ```

   El equipo responde `configuration saved to /etc/prisma-routing/prisma-routing.conf`.
2. **Copie el archivo de cada equipo al otro.** Para que un equipo verifique al otro, necesita tener su configuración. El VRRP no lleva ninguna configuración, así que llega como archivo:
   * el archivo que grabó el `save` del equipo A va a `/etc/prisma-routing/peer.conf` del equipo B;
   * el del B va a la misma ruta en el A.

   La copia se hace con `scp` desde una cuenta de administrador. `root` o `prisma-admin` pasan por un shell de verdad; desde dentro de la VTY, `start shell` abre uno. En el equipo B, por ejemplo:

   ```
   scp prisma-admin@<caixa-a>:/etc/prisma-routing/prisma-routing.conf /etc/prisma-routing/peer.conf
   ```


:::warning
**El archivo lleva los hashes de contraseña y las claves públicas de las cuentas del otro equipo.** No deje `peer.conf` legible para todos, ni copie ese archivo fuera de los dos equipos.

:::

**Copie de nuevo cada vez que cambie el otro equipo.** No hay sesión entre los dos: el `peer.conf` es lo último que se copió. El `show cgnat ha` imprime la fecha de la copia justamente para que un archivo viejo se note.

# Próximo paso

[Par: verificar el par](/s/wiki-es/doc/par-verificar-el-par-ED96mI4eIR)
