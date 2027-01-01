# replace pattern: cambiar un texto en muchas líneas

Esta página muestra cómo cambiar un valor que aparece en muchas líneas (un /30 que cambia, una VLAN renumerada) con un solo comando, en lugar de borrar y volver a escribir cada línea. Es la palabra de Junos para esto.


:::info
**En pocas palabras:** `replace pattern` reemplaza una expresión regular en toda la candidata, o solo dentro del nivel en el que usted está. Con `| compare` al final, solo muestra el resultado, sin guardar. Nada llega al equipo antes del `commit`.

:::

# Ejemplo comentado

Primero, el ensayo: `| compare` muestra la diferencia y el veredicto y **no guarda nada**:

```
prisma# [edit] replace pattern "200\.150\.0\.16/30" with 200.150.0.20/30 | compare
--- candidate
+++ after replace
@@ -31,3 +31,3 @@
 ip prefix-list CGN-IN seq 10 permit 100.64.0.0/22 le 32
-ip prefix-list CGN-OUT seq 10 permit 200.150.0.16/30
+ip prefix-list CGN-OUT seq 10 permit 200.150.0.20/30
 !
1 substitution(s) in 1 statement(s)
it passes the checks; nothing staged ('| compare' is a dry run)
```

Sin el `| compare`, el resultado va a la candidata. Aquí, dentro de un pool, el reemplazo vale solo para las líneas del pool:

```
prisma# [edit nat / cgnat / pool lab] replace pattern 4096 with 2048
1 substitution(s) in 1 statement(s)
staged in the candidate; 'show configuration compare' reviews it
```

Como el reemplazo cambia **solo la candidata**, `show configuration compare`, `commit check`, `commit confirmed` y `rollback` funcionan sobre el resultado como sobre líneas escritas.

# La sintaxis

```
replace pattern <regex> with <substituto> [upto <n>] [| compare]
```

| Parte | Qué hace |
|-------|----------|
| `<regex>` | la expresión a buscar, en el formato de Python. Un patrón con espacio, o con una `\|` que no es el pipe, va entre comillas |
| `with <substituto>` | el texto nuevo; acepta `\1` para reutilizar un grupo del patrón |
| `upto <n>` | reemplaza solo las `n` primeras ocurrencias, en el orden en que las muestra `show configuration` |
| `\| compare` | ensayo: muestra la diferencia y el veredicto, sin guardar nada |

El equipo indica cuántos reemplazos hizo.

# Dónde vale

| Dónde está usted | Qué se reemplaza |
|------------------|------------------|
| en la raíz       | la candidata completa |
| dentro de un nivel (`nat` > `cgnat`, un pool, `router bgp 65000`, una interfaz) | solo las declaraciones **dentro** de él, nunca el encabezado del propio nivel |

# Tres reglas, del lado conservador

* **Un patrón nunca atraviesa una declaración.** Cada declaración se compara sola, sin la sangría que la ubica; `^` es el principio de la declaración. Un patrón que coincide con el vacío (`a*`) y un sustituto que parte la declaración en dos se rechazan.
* `**!**` **no entra en el patrón:** en esta VTY empieza un comentario.
* **El nivel no se renombra a sí mismo.** Dentro de `pool lab`, el `replace` no cambia el nombre `lab`. Quien renombra es `rename`, que sigue las referencias.

# Qué se rechaza, y cómo

El resultado pasa por las mismas verificaciones que una línea escrita: cada declaración modificada se verifica en su nivel por el propio prompt (FRR incluido, para las líneas de enrutamiento) y después viene el `commit check`. Si algo se rechaza, **nada** queda en la candidata, y el rechazo indica la primera línea que falla y por qué:

```
error: line 34 of the result is refused; nothing staged
    route-map UPSTREAM-OUT allow 10
    not a statement FRR accepts here; nothing staged
    FRR answered: % Unknown command: route-map UPSTREAM-OUT allow 10
    '?' lists what this level takes
```

Un reemplazo que deja una referencia colgada (la lista de un pool renombrada a mano con `replace`, por ejemplo) lo rechaza el `commit check`, que indica qué quedó colgado:

```
error: the result fails the commit check; nothing staged
error: pool 'lab-a': prefix-list-outside CGN-OUT does not exist
    the pool's addresses come from an 'ip prefix-list' with at least one
    permit; write it, or name another
```

El `commit check` solo rechaza por lo que **este** reemplazo causó. Si la candidata ya no pasaba antes (un daemon detenido, un pool a medias), quien lo indica es el `commit`.

Por la API nada cambia: `ConfigService.Edit` acepta la línea como el prompt, y `SetConfig` ya recibe la candidata completa.

# Próximo paso

[rename: renombrar y seguir las referencias](/s/wiki-es/doc/rename-renombrar-y-seguir-las-referencias-OWzcXPzbgg)
