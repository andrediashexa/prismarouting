# save: grabar para sobrevivir al reinicio

Esta página explica `save`, el segundo paso que la gente olvida. Sin él, lo que usted aplicó desaparece en el próximo arranque.


:::info
**En pocas palabras:** `commit` hace que la configuración valga ahora. `save` graba la configuración **en vigor** en el disco. Ninguno de los dos implica el otro. Dentro de una ventana de `commit confirmed`, confirme primero y guarde después.

:::

# Ejemplo

```
prisma# [edit] commit
prisma# [edit] save
configuration saved to /etc/prisma-routing/prisma-routing.conf
```

`save` graba en `/etc/prisma-routing/prisma-routing.conf`, que es el archivo que el equipo carga en el arranque.

# Qué graba `save`

* Graba la configuración **en vigor**, no la candidata.
* Vale en el prompt `prisma>` **y en cualquier nivel del modo de configuración**: no hace falta salir del bloque en el que usted está. El `?` y el TAB lo ofrecen en todo nivel, junto con `commit` y `rollback`, y `save ?` responde `<Enter>`.
* Si la candidata tiene cambios que todavía no pasaron por commit, `save` **avisa y graba solo lo que está en vigor**, sin ellos:

```
the candidate holds changes that are not committed: what is saved is what is in effect, without them; 'commit' first to include them
```

No rechaza, para no dejar de grabar lo que ya vale. Y no graba la candidata, para no guardar por error algo que todavía no está vigente.

# `commit` y `save` son cosas distintas

| Situación | Qué pasa |
|-----------|----------|
| aplicada con commit y no guardada | desaparece en el próximo arranque |
| guardada, pero con la candidata todavía modificada | el archivo no tiene lo que está en la candidata; la candidata no es lo que está vigente |

La separación es intencional: *"que valga ahora"* y *"que siga valiendo después de reiniciar"* son dos decisiones. `commit confirmed` solo tiene sentido si la segunda no es automática.


:::warning
`**save**` **dentro de una ventana de** `**commit confirmed**` **graba en el disco un cambio que todavía no se confirmó.** El deshacer devuelve lo que está **vigente** y no reescribe el archivo. Entonces el equipo desharía ahora y traería el cambio de vuelta en el próximo arranque. Por eso `save` avisa:

```
warning: what you just saved has NOT been confirmed
    this box rolls the running configuration back at 2026-02-11T14:32:07Z, and
    does not touch the file you just wrote - so a reboot after that would bring
    the unconfirmed change back. Type 'commit' to confirm, then 'save' again
```

Confirme primero, guarde después.

:::

Mientras haya configuración pendiente de una placa que desapareció en el arranque, `save` se rechaza (`save: refused, nothing was written`); vea [Qué rechaza commit, y qué hacer](/s/wiki-es/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7).

# Cómo saber si salió bien

El equipo responde `configuration saved to /etc/prisma-routing/prisma-routing.conf`, sin el aviso de cambio no confirmado.

# Próximo paso

* [Qué pasa en el arranque](/s/wiki-es/doc/que-pasa-en-el-arranque-Ecgxc2B5Er)
