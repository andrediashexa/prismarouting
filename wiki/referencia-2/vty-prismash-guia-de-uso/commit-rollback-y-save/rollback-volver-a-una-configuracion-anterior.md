# rollback: volver a una configuración anterior

Esta página muestra cómo volver a una configuración que ya estuvo en vigor, o descartar lo que usted editó. Úsela después de un commit que salió mal.


:::info
**En pocas palabras:** `rollback <n>` carga una revisión antigua en la candidata, pero **no la aplica**. Usted la revisa y la aplica con `commit`, como cualquier otra edición. `rollback 1` es la vuelta atrás del último commit.

:::

# Ejemplo: deshacer el último commit

```
prisma# [edit] rollback 1
prisma# [edit] show configuration compare
prisma# [edit] commit
```


1. `rollback 1` carga en la candidata la revisión del commit anterior al último. El equipo responde `load complete (revision 1)`.
2. `show configuration compare` muestra lo que va a cambiar.
3. `commit` aplica la vuelta atrás.

# Los comandos

```
rollback <0-19>
```

| Comando | Qué hace |
|---------|----------|
| `rollback 0`, o `rollback` sin número | descarta lo que usted editó y devuelve la candidata a lo que está en vigor ahora (`candidate reset to the running configuration`) |
| `rollback 1` | la revisión del commit anterior al último — es la vuelta atrás de un commit que salió mal |
| `rollback <2-19>` | revisiones más antiguas, una por commit |
| `show rollback` | las revisiones guardadas: número, fecha y hora del commit en UTC, cuántos commits atrás, y el `comment` cuando lo hubo |

* Después de cargar una revisión, el equipo responde `load complete (revision <n>)` y sugiere el próximo paso: `show configuration compare` para revisar, `commit` para aplicar.
* Un número que no tiene revisión se rechaza con `revision <n> does not exist`.

# Cuántas revisiones y dónde quedan

Se mantienen las **20 revisiones** más recientes, en `/etc/prisma-routing/rollback/`. Cada `commit` que aplica algo graba una y empuja las demás una posición hacia atrás.

# Dónde funciona `rollback`

* En el modo operacional: allí ya **entra en el modo de configuración**, con la revisión como candidata.
* En cualquier nivel del modo de configuración, **excepto** dentro de un pool, de una cuenta (`user`) o de un usuario SNMP (`snmp-user`). En esos tres, haga `exit` antes. Allí ni siquiera se ofrece, porque cambiaría la candidata que el bloque está editando.

Cuando `rollback` no puede leer una revisión, el mensaje muestra la ruta y la línea completas, y el motivo partido debajo (el mismo formato del rechazo en el arranque, en [Qué pasa en el arranque](/s/wiki-es/doc/que-pasa-en-el-arranque-Ecgxc2B5Er)).

# Cómo saber si salió bien

Después del `commit`, `show configuration compare` responde `no differences`, y `show rollback` muestra la nueva revisión arriba.

# Próximo paso

* [save: grabar para sobrevivir al reinicio](/s/wiki-es/doc/save-grabar-para-sobrevivir-al-reinicio-5CVDU4nykX)
