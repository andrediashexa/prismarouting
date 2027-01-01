# Par: verificar el par

Tres lugares dicen si el par está montado: `show cgnat ha` (el par completo), `show interface` (un puerto) y el autotest de arranque. Esta página muestra lo que debe decir cada uno.

# 5. `show cgnat ha` en los dos equipos

```
show cgnat ha
```

La pantalla responde tres preguntas, en este orden.

**1. Qué mapea este equipo:** la huella digital del mapeo y los pools.

```
  this box
    mapping fingerprint  <digest>
    pools                <pools>
```

**2. Su papel:** cada router virtual, con el estado, las direcciones, la MAC virtual y la prioridad que está **anunciando**. En el equipo A, con todo en su lugar, el estado es `master, holding the address`; en el B, `backup`. Si la prioridad anunciada difiere de la configurada, la línea dice los dos números:

```
      priority           50 (configured 200, and something it tracks is down)
```

Eso es un cable desconectado, no un problema de VRRP.

**3. El par:** leído del `peer.conf`, con la fecha de la copia en la línea `copied`. Con los routers virtuales emparejados:

```
    every virtual router this box carries has one on the peer with the same id,
    the same address and a different priority
```

y con los pools iguales:

```
  the two boxes map every subscriber to the same public address and the same
  port block
```

| Aviso en lugar de eso | Qué significa | Qué hacer |
|-----------------------|---------------|-----------|
| la misma prioridad en los dos equipos | quién se queda con el servicio lo decide el direccionamiento | cambie la prioridad de uno de ellos |
| un router virtual que solo tiene un equipo | no hay reserva para esa dirección | declare el mismo id y dirección en el otro |
| un pool que no mapea de la misma forma | la conmutación cambia la dirección y el bloque de los suscriptores de ese pool | iguale el pool en los dos equipos y copie el `peer.conf` de nuevo |
| sin `peer.conf`, o ilegible | el equipo no afirma que los dos coinciden | haga la [copia del peer.conf](/s/wiki-es/doc/par-commit-save-y-la-copia-del-peerconf-Aun8heogeb) |

`show cgnat ha peer <arquivo>` compara contra otro archivo en lugar del `peer.conf`.

# 6. `show interface` dice el papel del puerto

Para mirar un solo puerto, durante una falla:

```
show interface enp1s0
```

En un puerto con router virtual, la pantalla trae el papel y cada dirección de servicio con la MAC virtual:

```
    vrrp 1      master, holding the address
                100.64.3.254 on 00:00:5e:00:01:01
```

En el equipo de reserva, la línea dice `backup`. Es el papel leído del dataplane, no la configuración. Un puerto sin router virtual no muestra ninguna línea.

# 7. El autotest de arranque

En cada arranque, el equipo compara las líneas `vrrp` del archivo guardado con lo que el dataplane realmente tiene, y lo dice en la consola:

```
  [ ok ] every virtual router the saved configuration names is on the
         dataplane: 1 holding an address, 1 standing by
```

Si el archivo declara un router que el dataplane no aceptó, la línea es `[FAIL]` y dice cuál (interfaz e id). El equipo está en el par solo en el papel, y el otro sostiene el servicio solo, sin reserva. El motivo del rechazo está en el journal de `prisma-routing`. Un equipo sin `vrrp` no recibe ninguna línea.

# Próximo paso

[Par: cambiar pools y volver al maestro](/s/wiki-es/doc/par-cambiar-pools-y-volver-al-maestro-4O8811ThcI)
