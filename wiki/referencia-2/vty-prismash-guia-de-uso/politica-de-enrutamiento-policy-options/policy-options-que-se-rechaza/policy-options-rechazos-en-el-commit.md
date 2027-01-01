# policy-options: rechazos en el commit

Algunos rechazos solo aparecen en el `commit`, cuando el equipo mira toda la configuración junta. Esta página lista cada uno y su mensaje. En todos, no se aplica nada.


:::info
**En pocas palabras:** el `commit` verifica que exista todo lo que citan los terms, que las políticas no se llamen en círculo y que el enrutamiento haya aceptado la traducción. Si el enrutamiento rechaza alguna línea, el commit se deshace y el equipo vuelve al estado anterior.

:::

# Un ejemplo

Un term que cita una lista que todavía no se creó se acepta en el prompt (usted puede escribir el term antes de la lista). En el `commit`, el equipo responde:

`policy-statement <política> term <term>: no prefix-list <lista>`

Cree la lista en `policy-options` y haga el `commit` de nuevo.

# Los rechazos

| En el `commit`, cuando hay | El equipo dice |
|--------------------------|----------------|
| Un term que cita una `prefix-list`, `community`, `large-community`, `extended-community`, `as-path` o política que no existe | `policy-statement <política> term <term>: no prefix-list <lista>` (o el tipo que sea); no se aplica nada |
| `set next-hop discard` en el `import` de un vecino eBGP directo sin `disable-connected-check` | `set next-hop discard is not resolved on a single-hop eBGP neighbor: add 'neighbor <vizinho> disable-connected-check', or the route is never installed and its traffic is forwarded` |
| Políticas que se llaman en círculo con `from policy` | `policy-statement <política>: from policy reaches itself again` |
| Un term `then reject` con `from policy X`, cuando X tiene un term con `from policy` que no es `then accept` | `policy-statement <política> term <term>: then reject with from policy X, and ...` |
| Un term con más de 10 combinaciones | `more than 10 combinations of neighbor, origin, local-preference, next-hop, validation-state and source-vrf; split it into terms` |
| Dos cosas que el traductor nombraría igual en FRR (vea abajo) | `policy-statement <política>: <um> and <outro> compile to the same FRR route-map <nome>; FRR keeps one object per name, so rename one of them` (o la lista que sea) |
| Una línea en la que se tradujo la política y que el daemon que la aplica rechazó, aunque la sintaxis haya pasado | `FRR refused <n> line(s) the routing policy compiled to`, con la política, el term y la línea; el commit se deshace y el equipo vuelve al estado anterior |

**Nombres que chocan en FRR.** FRR es el software de enrutamiento dentro del equipo, y guarda un objeto por nombre. Ejemplos de choque:

* una política llamada `X-SUB` o `X-NOT` al lado del mapa que llama el `from policy X`;
* un term `1-Ta` de la política `X` al lado del term `a` de la política `X-T1`;
* una community borrada con el mismo nombre que la lista de un term.

La solución es renombrar uno de los dos.

# Ver también

* [policy-options: qué se rechaza](/s/wiki-es/doc/policy-options-que-se-rechaza-HrmZmDACf6) — la página que reúne este tema
* [commit, rollback y save](/s/wiki-es/doc/commit-rollback-y-save-6sAWJkXNO3) — cómo el commit aplica y deshace
