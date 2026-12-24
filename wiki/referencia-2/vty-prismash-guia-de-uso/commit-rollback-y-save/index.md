# commit, rollback y save

El modelo es el de Juniper: usted edita una **configuración candidata**, la revisa y solo entonces la aplica. Nada de lo que escribe llega al equipo antes del `commit`.

```mermaid
flowchart LR
    E["editar"] --> C["candidata"]
    C -->|"show configuration compare"| C
    C -->|"commit check"| C
    C -->|commit| R["vigente<br/><i>vale ahora</i>"]
    R -->|save| D["en disco<br/><i>sobrevive al arranque</i>"]
    R -->|"rollback N"| C
    R -.->|"commit confirmed:<br/>sin confirmación, vuelve solo"| C
```

`commit` tiene dos páginas propias:

| Página | Qué trae |
|--------|----------|
| [commit y sus variantes](/s/wiki/doc/commit-y-sus-variantes-g3gL92zPl9) | las formas de `commit` y qué hace cada una |
| [Qué rechaza commit, y qué hacer](/s/wiki/doc/que-rechaza-commit-y-que-hacer-4CZedKOFk7) | los rechazos y la salida de cada uno |

## `rollback`

```
rollback <0-19>
```

Carga una revisión ya aplicada con commit en la candidata. **No se aplica** — se vuelve su candidata, que usted revisa y aplica con `commit`, como cualquier otra edición.

| Comando | Qué hace |
|---------|----------|
| `rollback 0`, o `rollback` sin número | descarta lo que usted editó y devuelve la candidata a lo que está vigente ahora (`candidate reset to the running configuration`) |
| `rollback 1` | la revisión del commit anterior al último — es la vuelta de un commit que salió mal |
| `rollback <2-19>` | revisiones más antiguas, una por commit |
| `show rollback` | las revisiones guardadas: número, fecha y hora del commit en UTC, cuántos commits atrás, y el `comment` cuando lo hubo |

Después de cargar una revisión el equipo responde `load complete (revision <n>)` y sugiere el próximo paso: `show configuration compare` para revisar, `commit` para aplicar. Un número que no tiene revisión se rechaza con `revision <n> does not exist`.

Se mantienen las **20 revisiones** más recientes, en `/etc/prisma-routing/rollback/`; cada `commit` que aplica algo graba una y empuja las demás una posición hacia atrás.

Funciona en el modo operacional — y ahí ya **entra al modo de configuración**, con la revisión como candidata — y en cualquier nivel del modo de configuración, salvo dentro de un pool, de una cuenta (`user`) o de un usuario SNMP (`snmp-user`): en esos tres, ejecute `exit` antes.

## `save` — el segundo paso que la gente olvida

`commit` hace que la configuración pase a estar vigente. `save` la graba en `/etc/prisma-routing/prisma-routing.conf` para que sobreviva al reinicio, y responde `configuration saved to /etc/prisma-routing/prisma-routing.conf`.

`save` es un comando del **modo operacional**. Graba la configuración **vigente**, no la candidata, y por eso no existe dentro del modo de configuración: salga con `exit` (desde cualquier nivel, `top` y después `exit`) y escriba `save` en el prompt `prisma>`.

**Son cosas diferentes y ninguna implica la otra.** Una configuración aplicada con commit y no guardada desaparece en el próximo arranque. Una configuración guardada pero con la candidata todavía modificada no es la que está vigente.

La separación es intencional: *"que pase a valer ahora"* y *"que siga valiendo después de reiniciar"* son dos decisiones, y el `commit confirmed` solo tiene sentido si la segunda no es automática.


:::warning
`save` dentro de una ventana de `commit confirmed` graba en disco un cambio que todavía no fue confirmado. El deshacer devuelve lo que está **vigente** y no reescribe el archivo — así que el equipo desharía ahora y traería el cambio de vuelta en el próximo arranque. Por eso el `save` advierte:

```
warning: what you just saved has NOT been confirmed
    this box rolls the running configuration back at 2026-02-11T14:32:07Z, and
    does not touch the file you just wrote - so a reboot after that would bring
    the unconfirmed change back. Type 'commit' to confirm, then 'save' again
```

Confirme primero, guarde después.

:::

## Inspeccionar antes de aplicar

```
show configuration            la candidata completa
show configuration compare    solo lo que cambia respecto de lo vigente
commit check                  valida sin tocar el equipo
```

`show configuration compare` responde `no differences` cuando la candidata es igual a lo vigente — es la forma de saber, antes de salir, si hay algo pendiente de aplicar.

Quién sería re-mapeado sale del `commit check` y, con los mismos números, del rechazo del `commit` común que pide `commit remap`.

Un reemplazo en muchas líneas puede verse antes de entrar en la candidata: `replace pattern <regex> with <sustituto> | compare` muestra la diferencia y dice si el resultado pasaría, sin guardar nada. `replace pattern` y `rename` cambian solo la candidata, así que todo lo que está en esta página — `show configuration compare`, `commit check`, `commit confirmed`, `rollback 0` — vale para el resultado igual que para líneas escritas. Ambos están en [VTY prismash — guía de uso](/s/wiki-es/doc/vty-prismash-guia-de-uso-gPIR8ZKwdC).

## Salir sin aplicar

`exit` en el nivel superior del modo de configuración vuelve al modo operacional y **descarta** la candidata. Si tenía algo que no se aplicó, el equipo advierte al salir — y lo descartado no vuelve:

```
warning: uncommitted changes were discarded (use 'commit' to apply them)
```

Después de un `commit` que aplicó todo, esa advertencia no aparece.

## En el arranque

`prisma-routing.service` ejecuta `prismash --load /etc/prisma-routing/prisma-routing.conf` después de que VPP acepta comandos.

El `--load` **rechaza el archivo completo** si hay una línea que la VTY no logra interpretar, en lugar de aplicar el resto. Esto es deliberado: ejecutándose sin nadie mirando, aplicar un archivo *menos una línea* dejaría diferentes la configuración en disco y la que está en ejecución, y alguien lo descubriría leyendo las dos mucho después.

Lo que el `--load` **no** rechaza, y por qué:

* **Una placa que el equipo no tiene.** Lo que depende de ella queda esperando, el resto arranca, y `show configuration pending` lista lo que quedó afuera — vea `this box has no interface <nombre>`, más arriba.
* **El** `**block-stride**` **de un pool** `**deterministic**`, que nunca tuvo efecto ahí. El pool arranca como ya funcionaba, el log de arranque dice `note: block-stride <n> dropped from pool <nombre>`, y hasta el próximo `save` el archivo en disco y la configuración en ejecución difieren en esa línea. El rechazo `block-stride applies to bpa pools only`, más arriba, explica por qué.
* **Palabras antiguas que cambiaron de nombre.** `mode dynamic` se lee como `mode bpa`, con la nota `note: 'mode dynamic' is now 'mode bpa' in pool <nombre>`, y `radius` dentro de `pppoe` se lee como `aaa` > `radius`; el archivo se vuelve a grabar con la forma nueva. Un pool NAT64 escrito dentro de `cgnat`, al contrario, se rechaza: va en `nat` > `nat64`, y el cambio no es automático.

El rechazo se lee en el arranque, en una consola de 80 columnas, así que se divide en partes que caben: la ruta del archivo y la línea rechazada salen **enteras**, cada una en su propia línea, para que usted pueda copiarlas y buscarlas; el motivo viene en texto corrido debajo.

```
error: refusing to load this file, these lines are not understood:
    /etc/prisma-routing/prisma-routing.conf
    line 2: password 6$Xq7kPz2r$4Pv3cJ9sQm2WdT1hRfLb8XkY6nAeUoZgC5iMt...
        (password: expected a crypt hash such as $y$... or $6$... (openssl
        passwd -6), not a plaintext password)
```

Lo mismo vale cuando el deshacer automático de un `commit confirmed` encuentra una línea así en lo que iba a restaurar, y cuando `rollback` no logra leer una revisión: la ruta y la línea quedan enteras, el motivo se divide.

# Ver también

* [Configuración de pool](/s/wiki-es/doc/configuracion-de-pool-Y3cACG9QHA) — qué cambios exigen `commit remap`
* [Operación y diagnóstico](/s/wiki-es/doc/operacion-y-diagnostico-iHMcBJQ91I) — el orden de arranque que aplica lo que se guardó
